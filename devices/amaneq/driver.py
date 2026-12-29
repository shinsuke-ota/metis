"""Native Python RBCP functions corresponding to the AMANEQ utilities."""
import asyncio
import socket
from contextlib import contextmanager
from functools import partial
from struct import Struct, unpack

HEADER = Struct("!BBBBI")
RBCP_PORT = 4660
RBCP_TIMEOUT = 0.25
REGISTER_BYTE_STEP = 0x10000
FIRMWARE = {0x60C4: "Str-LRTDC", 0x61C4: "Str-LRTDC-10G", 0xC480: "Str-HRTDC",
            0xF000: "MikumariClock-Root", 0xF100: "MikumariClock-Hub"}
HRTDC = 0xC480
# Firmware whose TDC and scaler sit on the main board, with the Str-LRTDC register map, and the number of
# main inputs. MikumariClock-Root/Hub carry Str-LRTDC's Streaming TDC and Scaler with 64 inputs
# (AMANEQ user guide: "入力チャンネル数が異なること以外は Str-LRTDC と同様… レジスタアドレスも全く同じ").
MAIN_CHANNELS = {0x60C4: 128, 0x61C4: 128, 0xF000: 64, 0xF100: 64}
TDC_FIRMWARE = (*MAIN_CHANNELS, HRTDC)
# MIKUMARI Utility kAddrHbfState (hul-common-lib RegisterMapCommon.hh), as set_hbfstate writes it.
# 1 = heartbeat frames in DAQ running state, 0 = idle. Only the root of the clock network decides;
# the state reaches the other boards through LACCP. A standalone board is always on.
HBF_STATE = 0x00B00000
SYSTEM_WORDS = 18
COUNTER_MODULUS = 1 << 32
FRAME_MODULUS = 1 << 24
FRAME_SECONDS = 524.288e-6

BRIDGE = {"up": 0x30000000, "low": 0x40000000}
SLOT_BITS = {"up": 1, "low": 2}
DDR_INIT = 0x20200000
DDR_CONTROL = 0x20300000
DDR_STATUS = 0x20400000
MZN_TEST_MODE = 0x1000
MZN_CALIBRATION = 0x1010
MZN_LUT_STATUS = 0x2030
MZN_LUT_SWITCH = 0x2020
MZN_SCALER_FIFO = 0x8100


@contextmanager
def connect(host):
    """指定 IPv4 アドレスの UDP 4660 番に接続するコンテキストマネージャー。

    `with connect(host) as board:` 内で同じボードの操作を順に await する。
    スコープを出るとソケットを閉じる。通信失敗時は ConnectionError。
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect((host, RBCP_PORT))
            sock.setblocking(False)
            board = Board(sock)
            try:
                yield board
            finally:
                board.close()
    except OSError as exc:
        if isinstance(exc, ConnectionError):
            raise
        raise ConnectionError(f"RBCP {host}: {exc}") from exc


class Board:
    def __init__(self, sock):
        """接続済みのノンブロッキング UDP ソケット sock を受け取る。通常は connect を使う。"""
        self.sock = sock
        self.transaction = 0
        self.loop = None
        self.reply = None  # Future of the exchange in progress

    def close(self):
        """ソケットの監視をやめる。ソケット自体は閉じない。"""
        if self.loop:
            self.loop.remove_reader(self.sock)
            self.loop = None

    def _receive(self):
        """Event loop callback: hand the reply to the exchange in progress, dropping late ACKs of earlier ones."""
        try:
            data = self.sock.recv(512)
        except BlockingIOError:
            return
        except OSError as exc:
            if self.reply and not self.reply.done():
                self.reply.set_exception(exc)
            return
        # A packet too short to carry a transaction ID is passed on, and refused by exchange.
        if self.reply and not self.reply.done() and (len(data) < HEADER.size or data[2] == self.transaction):
            self.reply.set_result(data)

    async def exchange(self, command, address, size, payload=b""):
        """RBCP 要求を１件送信し、ACK のデータ部分を bytes で返す。

        command は読み出し 0xc0 または書き込み 0x80。address はバスアドレス、
        size はバイト数。書き込み時は同じ長さの payload を渡す。
        タイムアウト、バスエラー、ACK の不一致は ConnectionError。
        """
        # A scaler read takes hundreds of exchanges, so the socket stays registered with the event loop
        # and each exchange costs one future and one timer.
        if self.loop is None:
            self.loop = asyncio.get_running_loop()
            self.loop.add_reader(self.sock, self._receive)
        self.transaction = (self.transaction + 1) % 256
        expected = (0xff, command | 0x08, self.transaction, size, address)
        self.reply = reply = self.loop.create_future()
        timer = self.loop.call_later(RBCP_TIMEOUT, self._time_out, reply)
        try:
            self.sock.send(HEADER.pack(0xff, command, self.transaction, size, address) + payload)
            packet = await reply
        except TimeoutError as exc:
            raise ConnectionError(f"RBCP 0x{address:08x}: タイムアウト") from exc
        finally:
            timer.cancel()
            self.reply = None
        if len(packet) < HEADER.size:
            raise ConnectionError("RBCP 応答が短すぎます")
        data = packet[HEADER.size:]
        if HEADER.unpack_from(packet) != expected or (command == 0xc0 and len(data) != size):
            raise ConnectionError(f"RBCP 0x{address:08x}: 応答不一致またはバスエラー")
        if command == 0x80 and data not in (b"", payload):
            raise ConnectionError(f"RBCP 0x{address:08x}: 書き込み ACK 不一致")
        return data

    @staticmethod
    def _time_out(reply):
        if not reply.done():
            reply.set_exception(TimeoutError())

    async def read_register(self, address, width=1):
        """本体の address から width バイトを読み、リトルエンディアンの整数を返す。

        address はレジスタの先頭アドレス。後続バイトは 0x10000 刻みで読む。
        UDP 通信失敗時は ConnectionError。
        """
        data = bytearray()
        for index in range(width):
            data.extend(await self.exchange(0xc0, address + index * REGISTER_BYTE_STEP, 1))
        return int.from_bytes(data, "little")

    async def write_register(self, address, value, width=1):
        """本体の address に符号なし整数 value を width バイトで書く。

        後続バイトのアドレスは 0x10000 刻み。戻り値は None。
        値が幅に収まらない場合は OverflowError、通信失敗時は ConnectionError。
        """
        for index, byte in enumerate(value.to_bytes(width, "little")):
            await self.exchange(0x80, address + index * REGISTER_BYTE_STEP, 1, bytes([byte]))

    async def _mzn_byte(self, slot, address, command, byte=0):
        """slot のブリッジに１バイト分の要求を発行する。読み出し結果は呼び出し側で回収する。"""
        base = BRIDGE[slot]
        await self.write_register(base, command << 24 | address << 8 | byte, 4)
        await self.write_register(base + 0x01000000, 0)

    async def _read_mzn_fifo(self, slot, words):
        """slot のスケーラー FIFO から words ワード（各 4 バイト）を読み、bytes で返す。

        ブリッジは書かれた要求の 4 バイトを実行後も保持する（common-src の BctBridgePrimary.vhd）。
        そこで要求の全体は 1 ワードに 1 回だけ書き、続く 3 バイトは変わる番地の下位だけを書く。
        毎ワード書き直すのは、他のプログラムが途中でブリッジを使ったとき、残った要求を
        長く実行し続けないため。
        """
        base = BRIDGE[slot]
        data = bytearray()
        for _ in range(words):
            await self._mzn_byte(slot, MZN_SCALER_FIFO, 0x20)
            data.append(await self.read_register(base + 0x00100000))
            for index in range(1, 4):
                await self.write_register(base + REGISTER_BYTE_STEP, (MZN_SCALER_FIFO + index) & 0xff)
                await self.write_register(base + 0x01000000, 0)
                data.append(await self.read_register(base + 0x00100000))
        return bytes(data)

    async def read_mzn_register(self, slot, address, width=1):
        """HRTDC の slot（"up" または "low"）で address から width バイトを読む。

        メザニンの後続バイトは連続アドレス。符号なし整数を返す。
        通信失敗時は ConnectionError。
        """
        data = bytearray()
        for index in range(width):
            await self._mzn_byte(slot, address + index, 0x20)
            data.append(await self.read_register(BRIDGE[slot] + 0x00100000))
        return int.from_bytes(data, "little")

    async def write_mzn_register(self, slot, address, value, width=1):
        """HRTDC の slot（"up" または "low"）で address に value を width バイトで書く。

        メザニンの後続バイトは連続アドレス。戻り値は None。
        値が幅に収まらない場合は OverflowError、通信失敗時は ConnectionError。
        """
        for index, byte in enumerate(value.to_bytes(width, "little")):
            await self._mzn_byte(slot, address + index, 0x10, byte)

    async def get_version(self):
        """ファームウェアの (ID の整数, "メジャー.マイナー" の文字列) を返す。

        通信失敗時は ConnectionError。
        """
        version = await self.read_register(0xe0100000, 4)
        return version >> 16, f"{version >> 8 & 0xff}.{version & 0xff}"

    async def show_mikumari(self):
        """ポート別の CBT・MIKUMARI・LACCP 状態、IDELAY、ビットスリップ数を文字列で返す。

        ポートの詳細を読む際はボードのポート選択レジスタを切り替える。
        通信失敗時は ConnectionError。
        """
        count = await self.read_register(0x02000000)
        if count > 32:
            raise ConnectionError(f"MIKUMARI ポート数が不正です: {count}")
        states = [await self.read_register(address, 4) for address in (0, 0x00500000, 0x00600000)]
        rows = ["Port  CBT   MIKUMARI  LACCP  IDELAY  Bitslip"]
        for port in range(count):
            await self.write_register(0x01000000, port)
            tap = await self.read_register(0x00100000)
            slip = await self.read_register(0x00300000)
            cbt, link, sync = ("UP" if value & (1 << port) else "DOWN" for value in states)
            rows.append(f"{port:4}  {cbt:4}  {link:8}  {sync:5}  {tap:6}  {slip:7}")
        if not count:
            rows.append("MIKUMARI ポートなし")
        return "\n".join(rows)

    async def _latch(self, read, write, reset, latch, status):
        """read/write で FIFO 状態を確認し、残データがあれば FIFO をリセットしてラッチする。

        reset、latch、status は対象の各レジスタアドレス。ラッチ不可時は ConnectionError。
        """
        if not await read(status) & 1:
            await write(reset, 4)
            await write(reset, 0)
        await read(latch)
        for _ in range(10):
            if not await read(status) & 1:
                return
            await asyncio.sleep(0.001)
        raise ConnectionError("スケーラーをラッチできませんでした")

    async def read_scr(self, channels=128):
        """Str-LRTDC 系本体のフリーランスケーラーをラッチして読む。

        戻り値は (24 bit ハートビートフレーム番号, 稼働時間カウンタの生値, CH 0– の積算値)。
        channels は期待するチャンネル数。None ならボードの kAddrNumCh が示す数をそのまま使う
        （MikumariClock-Root/Hub はチャンネル数が公開資料に書かれていないため）。
        通信失敗やスケーラーデータ異常時は ConnectionError。
        """
        size = await self.read_register(0x80200000)
        if channels is None:
            if size <= SYSTEM_WORDS:
                raise ConnectionError(f"スケーラーデータ長が不正です: {size} words")
        else:
            validate_scaler_size(size, channels)
        await self._latch(self.read_register, self.write_register, 0x80000000, 0x80100000, 0x80300000)
        data = bytearray()
        for offset in range(0, size * 4, 128):
            data.extend(await self.exchange(0xc0, 0x81000000, min(128, size * 4 - offset)))
        return scaler_sample(unpack(f"<{size}I", data))

    async def read_mzn_scr(self, slot):
        """HRTDC の slot（"up" または "low"）のフリーランスケーラー 32 ch を読む。

        戻り値は (24 bit ハートビートフレーム番号, 稼働時間カウンタの生値, スロット内 CH 0–31 の積算値)。
        通信失敗やスケーラーデータ異常時は ConnectionError。
        """
        read = partial(self.read_mzn_register, slot)
        write = partial(self.write_mzn_register, slot)
        size = await read(0x8020)
        validate_scaler_size(size, 32)
        await self._latch(read, write, 0x8000, 0x8010, 0x8030)
        data = await self._read_mzn_fifo(slot, size)
        return scaler_sample(unpack(f"<{size}I", data))

    async def gen_user_reset(self):
        """本体側のユーザーリセットを発行する。戻り値は None。通信失敗時は ConnectionError。"""
        await self.write_register(0xe0000000, 0)

    async def gen_mzn_userreset(self, slot):
        """HRTDC の slot（"up" または "low"）にリセットパルスを送る。

        戻り値は None。不正な slot は ValueError、通信失敗時は ConnectionError。
        """
        if slot not in SLOT_BITS:
            raise ValueError('メザニンのリセット対象は "up" または "low" です')
        control = await self.read_register(DDR_CONTROL)
        await self.write_register(DDR_CONTROL, control | (SLOT_BITS[slot] << 4))
        await self.write_register(DDR_CONTROL, control)

    async def _align_ddr(self, slot):
        """slot の DDR をテストモードで最大５回調整し、整列できたかを bool で返す。"""
        bit = SLOT_BITS[slot]
        await self.write_register(DDR_CONTROL, bit | (bit << 2))
        for _ in range(5):
            await self.write_mzn_register(slot, MZN_TEST_MODE, 1)
            try:
                await self.write_register(DDR_INIT, 0)
                await asyncio.sleep(1)
                if await self.read_register(DDR_STATUS) & bit:
                    return True
            finally:
                await self.write_mzn_register(slot, MZN_TEST_MODE, 0)
        return False

    async def _calibrate_lut(self, slot):
        """slot の較正 LUT が準備完了になるまで待ち、切り替えを要求する。

        成功時は True、準備期限を超えた場合は False。通信失敗時は ConnectionError。
        """
        ready = False
        await self.write_mzn_register(slot, MZN_CALIBRATION, 1)
        try:
            await asyncio.sleep(1)
            deadline = asyncio.get_running_loop().time() + 15
            while asyncio.get_running_loop().time() < deadline:
                if await self.read_mzn_register(slot, MZN_LUT_STATUS) & 1:
                    ready = True
                    break
                await asyncio.sleep(0.05)
        finally:
            await self.write_mzn_register(slot, MZN_CALIBRATION, 0)
        if ready:
            await self.write_mzn_register(slot, MZN_LUT_SWITCH, 1)
        return ready

    async def initialize(self, slots):
        """指定スロットの DDR 整列と較正 LUT の準備を行う。

        slots は装着済みの "up" / "low" のリスト。本体・メザニンのリセットと
        TDC 制御レジスタ設定を済ませてから呼ぶ。通常はモジュール関数 initialize を使う。
        {slot: {"ddr": bool, "lut": bool}} を返す。通信失敗時は ConnectionError。
        """
        slots = validate_mzn_slots(slots)
        aligned = {}
        # The official two-slot sequence places Lower in test mode first.
        try:
            if "low" in slots:
                await self.write_mzn_register("low", MZN_TEST_MODE, 1)
            for slot in slots:
                aligned[slot] = await self._align_ddr(slot)
        finally:
            try:
                if "low" in slots and "low" not in aligned:
                    await self.write_mzn_register("low", MZN_TEST_MODE, 0)
            finally:
                await self.write_register(DDR_CONTROL, sum(SLOT_BITS[s] << 2 for s in slots))
        return {slot: {"ddr": aligned[slot], "lut": aligned[slot] and await self._calibrate_lut(slot)}
                for slot in slots}


def validate_scaler_size(words, channels):
    """スケーラーの words がシステム情報 18 ワードと channels の合計か確認する。

    一致すれば None、不一致なら ConnectionError。双方の引数の単位はワード。
    """
    if words != SYSTEM_WORDS + channels:
        raise ConnectionError(f"スケーラーデータ長が不正です: {words} words")


def scaler_sample(words):
    """検証済みのスケーラーワード列から (フレーム番号, 稼働時間, 積算値列) を取り出す。

    AMANEQ のシステム情報の第2ワードがハートビートフレーム番号。
    """
    fine, frame, uptime = words[:3]
    if fine >= 1 << 16 or frame >= FRAME_MODULUS:
        raise ConnectionError("スケーラーのラッチ時刻が不正です")
    return frame, uptime, words[SYSTEM_WORDS:]


async def get_version(host):
    """host のファームウェアを識別し、(ID の整数, バージョン文字列) を返す。

    一時的に RBCP 接続を開く。通信失敗時は ConnectionError。
    """
    with connect(host) as board:
        return await board.get_version()


async def read_hbf_state(host):
    """host の heartbeat frame 状態レジスタを読み、True（on）/ False（off）を返す。"""
    with connect(host) as board:
        return bool(await board.read_register(HBF_STATE) & 1)


async def set_hbf_state(host, on):
    """set_hbfstate と同じく heartbeat frame 状態を on/off にし、読み戻して確かめる。

    読み戻しが一致しなければ ConnectionError。
    """
    with connect(host) as board:
        await board.write_register(HBF_STATE, 1 if on else 0)
        if bool(await board.read_register(HBF_STATE) & 1) != bool(on):
            raise ConnectionError("heartbeat frame 状態の読み戻しが一致しません")
    return bool(on)


async def show_mikumari(host):
    """host の MIKUMARI ポート診断結果を表示用文字列で返す。

    一時的に RBCP 接続を開く。通信失敗時は ConnectionError。
    """
    with connect(host) as board:
        return await board.show_mikumari()


async def read_scaler(host, slot, firmware=None):
    """host の指定スケーラーをラッチして、そのサンプルを返す。

    slot は Str-LRTDC 系なら "main"、HRTDC なら "up" または "low"。
    同じ slot から取得した前回値と今回値を channel_rates に渡すと Hz に換算できる。
    通信失敗やデータ異常時は ConnectionError。
    """
    with connect(host) as board:
        if slot == "main":
            return await board.read_scr(128 if firmware in (None, 0x60C4, 0x61C4) else None)
        return await board.read_mzn_scr(slot)


def frame_delta(previous, current):
    if previous is None:
        return None
    previous_frame, previous_uptime, _ = previous
    frame, uptime, _ = current
    # The real-time counter also wraps. A large backward jump indicates a reset.
    if (uptime - previous_uptime) % COUNTER_MODULUS >= COUNTER_MODULUS // 2:
        return None
    return (frame - previous_frame) % FRAME_MODULUS


def channel_rates(previous, current):
    """同じメザニンの連続サンプルから、フレーム差分を使って Hz を求める。"""
    counts = current[2]
    frames = frame_delta(previous, current)
    if not frames:
        return [None] * len(counts)
    elapsed = frames * FRAME_SECONDS
    return [((count - old) % COUNTER_MODULUS) / elapsed for old, count in zip(previous[2], counts)]


def mask_registers(slots, channels=128):
    """slots に対応する (先頭 CH 番号, メザニン指定の引数タプル, アドレス) の一覧を返す。

    Str-LRTDC 系には ["main"]、HRTDC には装着済みの "up" / "low" のリストを渡す。
    """
    if slots == ["main"]:
        # kTdcMaskMainU/MainD (0–63) and, on 128-input firmware, kTdcMaskMznU/MznD (64–127)
        return [(channel, (), 0x10000000 + (channel // 32 << 20))
                for channel in range(0, channels, 32)]
    return [(0 if slot == "up" else 32, (slot,), 0x2040) for slot in slots]


async def update_mask(host, slots, channels, masked, *, replacement=None, unmask_channels=(), inputs=128):
    """host の channels を masked=True でマスクし、False で解除する。

    slots は mask_registers と同じ形式。CH 番号は本体 0–127、HRTDC 上 0–31、下 32–63。
    変更値を読み戻し、現在マスクされている CH 番号の一覧を返す。
    unmask_channels は同じ読み書きで解除するチャンネル。
    replacement=(先頭 CH, 32 bit マスク値) は指定レジスタを一括設定する。
    channels=[] かつ replacement=None なら読み出しのみ。読み戻し不一致は ConnectionError。
    複数レジスタを更新する途中で失敗した場合、先に成功した変更は機器に残る。
    """
    result = []
    with connect(host) as board:
        for first, slot, address in mask_registers(slots, inputs):
            read = board.read_mzn_register if slot else board.read_register
            write = board.write_mzn_register if slot else board.write_register
            bits = sum(1 << (channel - first) for channel in channels if first <= channel < first + 32)
            value = await read(*slot, address, 4)
            clear = sum(1 << (channel - first) for channel in unmask_channels if first <= channel < first + 32)
            target = (value | bits if masked else value & ~bits) & ~clear
            if replacement is not None and first == replacement[0]:
                target = replacement[1]
            if value != target:
                await write(*slot, address, target, 4)
                value = await read(*slot, address, 4)
                if value != target:
                    raise ConnectionError(f"CH {first}–{first + 31}: TDC マスクの読み戻し不一致")
            result.extend(first + bit for bit in range(32) if value & (1 << bit))
    return result


# Streaming TDC control registers, from amaneq-soft StrHRTDC/FwFuncs/RegisterMap.hh (HR-TDC: mezzanine
# local address) and StrLRTDC/RegisterMap.hh (LR-TDC, also MikumariClock-Root/Hub: base address).
# Add an entry here to offer another register. "bits" lists named flags (the value is their OR),
# "choices" lists the allowed values, otherwise any value up to the mask. A write_only register cannot
# be read back, so the value METIS last wrote is shown instead.
TDC_REGISTERS = {
    "bypass": {
        "label": "バイパス（kEnBypass）", "hr": (0x2050, 1, 0x3), "lr": (0x10400000, 1, 0x7),
        "bits": [{"bit": 0x1, "name": "tdc_delay", "label": "TDC delay をバイパス"},
                 {"bit": 0x2, "name": "pairing", "label": "ペアリング（前後エッジの組）をバイパス"},
                 {"bit": 0x4, "name": "laccp_offset_correction", "label": "LACCP オフセット補正をバイパス",
                  "lr_only": True}],
    },
    "tot_filter": {
        "label": "TOT フィルター（kTotFilterCtrl）", "hr": (0x2060, 1, 0x3), "lr": (0x10500000, 1, 0x3),
        "bits": [{"bit": 0x1, "name": "enable", "label": "TOT フィルターを有効にする"},
                 {"bit": 0x2, "name": "zero_through", "label": "TOT = 0 のヒットは通す"}],
    },
    "tot_min": {"label": "TOT 下限（kTotMinTh）", "hr": (0x2070, 3, 0x3FFFFF), "lr": (0x10600000, 2, 0xFFFF)},
    "tot_max": {"label": "TOT 上限（kTotMaxTh）", "hr": (0x2080, 3, 0x3FFFFF), "lr": (0x10700000, 2, 0xFFFF)},
    "trigger_emulation": {
        "label": "トリガーエミュレーション（kTrgEmuCtrl）", "hr": (0x2090, 1, 0x3), "lr": (0x10800000, 1, 0x3),
        "bits": [{"bit": 0x1, "name": "trigger_mode", "label": "トリガーモード"},
                 {"bit": 0x2, "name": "veto_mode", "label": "veto モード"}],
    },
    "trigger_emulation_delay": {"label": "トリガーエミュレーションの遅延（kTrgEmuDelay）",
                                "hr": (0x20A0, 1, 0xFF), "lr": (0x10900000, 1, 0xFF)},
    "trigger_emulation_width": {"label": "トリガーエミュレーションの幅（kTrgEmuWidth）",
                                "hr": (0x20B0, 2, 0xFFFF), "lr": (0x10A00000, 2, 0xFFFF)},
    "hbf_throttling": {
        "label": "heartbeat frame の間引き（kHbfThrottCtrl）", "hr": (0x20C0, 1, 0xF), "lr": (0x10B00000, 1, 0xF),
        "choices": [{"value": 0x0, "label": "なし"}, {"value": 0x1, "label": "1/2（2 の倍数のフレームだけ）"},
                    {"value": 0x2, "label": "1/4"}, {"value": 0x4, "label": "1/8"}, {"value": 0x8, "label": "1/16"}],
    },
    "self_recovery": {
        "label": "自己復帰モード（kSelfRecoveryMode）", "hr": (0x20E0, 1, 0x1), "lr": (0x10D00000, 1, 0x1),
        "bits": [{"bit": 0x1, "name": "enable", "label": "自己復帰モードを有効にする"}],
    },
    "user_register": {"label": "ユーザーレジスタ（kHbdUserReg、heartbeat delimiter に入る 16 bit）",
                      "hr": (0x20D0, 2, 0xFFFF), "lr": (0x10C00000, 2, 0xFFFF), "write_only": True},
}


def tdc_register(name, slots):
    """(address, bytes, allowed bits) of a TDC register for slots ("main" or HRTDC "up"/"low")."""
    spec = TDC_REGISTERS.get(name)
    if spec is None:
        raise ValueError(f"未対応の TDC レジスタです: {name}")
    return spec["lr" if list(slots) == ["main"] else "hr"]


def check_tdc_register(name, slots, value):
    """Raise ValueError unless value can be written to the named register of this TDC type."""
    _, _, allowed = tdc_register(name, slots)
    spec = TDC_REGISTERS[name]
    if type(value) is not int or value < 0 or value & ~allowed:
        raise ValueError(f"{name} に書ける値は 0〜0x{allowed:x} です")
    if "choices" in spec and value not in [choice["value"] for choice in spec["choices"]]:
        raise ValueError(f"{name} に書ける値は " + ", ".join(f"0x{c['value']:x}" for c in spec["choices"]) + " です")


async def read_tdc_registers(host, slots):
    """Every TDC_REGISTERS value: {name: {slot: int}}."""
    result = {}
    with connect(host) as board:
        for name, spec in TDC_REGISTERS.items():
            if spec.get("write_only"):
                continue
            address, width, _ = tdc_register(name, slots)
            result[name] = {}
            for slot in slots:
                if slot == "main":
                    result[name][slot] = await board.read_register(address, width)
                else:
                    result[name][slot] = await board.read_mzn_register(slot, address, width)
    return result


async def write_tdc_register(host, slots, name, value):
    """Write value to the named TDC register of every slot and read it back: {slot: int}.

    Same as amaneq-soft's write_register / write_mzn_register <ip> [up|low] <addr> <value> <bytes>.
    A read-back mismatch raises ConnectionError; slots written before it keep the new value.
    """
    check_tdc_register(name, slots, value)
    address, width, _ = tdc_register(name, slots)
    spec = TDC_REGISTERS[name]
    result = {}
    with connect(host) as board:
        for slot in slots:
            if slot == "main":
                await board.write_register(address, value, width)
            else:
                await board.write_mzn_register(slot, address, value, width)
            if spec.get("write_only"):
                result[slot] = value  # cannot be read back
                continue
            if slot == "main":
                result[slot] = await board.read_register(address, width)
            else:
                result[slot] = await board.read_mzn_register(slot, address, width)
            if result[slot] != value:
                raise ConnectionError(f"{name} ({slot}) の読み戻しが一致しません: 0x{result[slot]:x}")
    return result


# FPGA temperature and supply voltages through the XADC in the Self Diagnosis System, as hul-common-lib's
# read_xadc (base) and amaneq-soft's read_mzn_xadc (HRTDC mezzanine: temperature only) read them.
XADC_BASE = {"status": 0xC0000000, "mode": 0xC0100000, "addr": 0xC0200000, "dout": 0xC0400000,
             "execute": 0xC0F00000}
XADC_MZN = {"status": 0xC000, "mode": 0xC010, "addr": 0xC020, "dout": 0xC040, "execute": 0xC050}
XADC_CHANNELS = {"temperature": 0x0, "vccint": 0x1, "vccaux": 0x2}


def xadc_value(name, raw):
    code = raw >> 4
    return round(code * 503.975 / 0x1000 - 273.15, 2) if name == "temperature" else round(3.0 * code / 0x1000, 4)


async def read_xadc(host, slots=()):
    """{"base": {...}, "up"/"low": {...}} with temperature (°C), vccint/vccaux (V, base only) and alarms."""
    result = {}
    with connect(host) as board:
        targets = [("base", XADC_BASE, list(XADC_CHANNELS))]
        targets += [(slot, XADC_MZN, ["temperature"]) for slot in slots if slot in BRIDGE]
        for target, regs, names in targets:
            if target == "base":
                read, write = board.read_register, board.write_register
            else:
                read = partial(board.read_mzn_register, target)
                write = partial(board.write_mzn_register, target)
            await write(regs["mode"], 0)  # DRP read mode
            values = {}
            for name in names:
                await write(regs["addr"], XADC_CHANNELS[name])
                await write(regs["execute"], 1)
                values[name] = xadc_value(name, await read(regs["dout"], 2))
            status = await read(regs["status"])
            values["alarms"] = [label for bit, label in ((0x1, "over_temperature"), (0x2, "temperature_alarm"),
                                                         (0x4, "vccint_alarm")) if status & bit]
            result[target] = values
    return result


def validate_mzn_slots(slots):
    """HRTDC 初期化の対象を検証し、スロットのタプルを返す。"""
    slots = tuple(slots)
    if not slots or any(slot not in SLOT_BITS for slot in slots) or len(set(slots)) != len(slots):
        raise ValueError('初期化には "up" または "low" を重複なしで指定してください')
    return slots


async def initialize(host, slots):
    """host の HRTDC をリセットし、指定スロットを初期化する。

    slots は装着済みの "up" / "low" のリスト。例えば await initialize(host, ["up"])。
    本体、メザニン、TDC 制御レジスタの順に準備し、DDR と LUT を初期化する。
    取得中のボードへの個別操作やスケーラー読み出しと並行して呼ばない。
    {slot: {"ddr": bool, "lut": bool}} を返す。通信失敗時は ConnectionError。
    """
    slots = validate_mzn_slots(slots)
    with connect(host) as board:
        await board.gen_user_reset()
        for slot in slots:
            await board.gen_mzn_userreset(slot)
        for slot in slots:
            await board.write_mzn_register(slot, 0x2010, 0, 1)
        return await board.initialize(slots)
