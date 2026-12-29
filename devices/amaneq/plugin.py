"""AMANEQ slow control and free-running scaler monitoring."""
import asyncio
from ipaddress import IPv4Address
from time import monotonic, time
from uuid import uuid4

from devices.base import BaseDevice, DeviceStatus
from . import driver

# One lock per board address, shared by every AMANEQ instance in this node. RBCP sequences such as a
# scaler latch-and-read must not interleave with other accesses to the same board, even when the board
# is registered twice (e.g. once as the clock root, once for its scalers).
BOARD_LOCKS = {}
TICK = 1  # seconds between the node's calls of tick()
XADC_INTERVAL = 10  # seconds between FPGA temperature and voltage reads


def board_lock(host):
    return BOARD_LOCKS.setdefault(host, asyncio.Lock())


class AmaneqDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.host = ""
        self.mezzanine = "up"
        self.scaler_interval = 1
        self.next_poll = 0
        self.scaler_frames = {}
        self.firmware = None
        self.version = None
        self.channels = []
        self.mask = None
        self.previous = {}
        self.slot_times = {}
        self.error = ""
        self.hbf_state = None
        self.tdc_registers = None
        self.xadc = None
        self.xadc_at = None
        self.unsaved_channels = []  # scaler channels that are left out of the history
        self.scaler_time = None  # when the values were read, for the history
        self.xadc_time = None
        self.job = None
        self.poll_task = None
        self.job_task = None
        self.lock = asyncio.Lock()

    def settings(self):
        return {"host": self.host, "mezzanine": self.mezzanine, "scaler_interval": self.scaler_interval,
                "unsaved_channels": self.unsaved_channels}

    def restore_settings(self, settings):
        host = settings.get("host", "").strip()
        mezzanine = settings.get("mezzanine", "up")
        if mezzanine not in ("up", "low", "both"):
            raise ValueError("メザニンは up、low、both のいずれかです")
        self.host = str(IPv4Address(host)) if host else ""
        self.mezzanine = mezzanine
        self.scaler_interval = settings.get("scaler_interval", 1)
        self.unsaved_channels = settings.get("unsaved_channels", [])

    def slots(self):
        if self.firmware == driver.HRTDC:
            return ["up", "low"] if self.mezzanine == "both" else [self.mezzanine]
        return ["main"] if self.firmware in driver.TDC_FIRMWARE else []

    def register_specs(self):
        """TDC register definitions for this board's TDC type, for the screen."""
        slots = self.slots()
        kind = "lr" if slots == ["main"] else "hr"
        return {name: {"label": spec["label"], "address": spec[kind][0], "bytes": spec[kind][1],
                       "max": spec[kind][2], "write_only": spec.get("write_only", False),
                       "choices": spec.get("choices"),
                       "bits": [bit for bit in spec.get("bits", []) if kind == "lr" or not bit.get("lr_only")]
                       if "bits" in spec else None}
                for name, spec in driver.TDC_REGISTERS.items()} if slots else {}

    def main_inputs(self):
        return driver.MAIN_CHANNELS.get(self.firmware, 128)

    def tick(self):
        # The node calls this about once a second, sometimes slightly early, so a read may start a little
        # before it is due: waiting for the next call would skip a second.
        now = monotonic()
        if (self.host and not self.busy() and (self.poll_task is None or self.poll_task.done())
                and now >= self.next_poll - TICK / 4):
            # Count from the due time to keep the average interval, but do not hurry to make up for lost time.
            self.next_poll = max(self.next_poll, now - TICK / 2) + self.scaler_interval
            self.poll_task = asyncio.create_task(self.poll())

    def busy(self):
        return self.job is not None and self.job["state"] in ("queued", "running")

    async def close(self):
        # Let a reset/initialization sequence finish before replacing this instance.
        if self.job_task:
            await self.job_task
        if self.poll_task:
            self.poll_task.cancel()
            await asyncio.gather(self.poll_task, return_exceptions=True)

    async def poll(self):
        async with self.lock, board_lock(self.host):
            if self.busy() or not self.host:
                return
            try:
                await self.read_now()
            except ConnectionError:
                pass

    async def identify(self):
        """Read which firmware answers at this address; call with the locks held."""
        firmware, version = await driver.get_version(self.host)
        if (firmware, version) != (self.firmware, self.version):
            self.previous.clear()
            self.mask = None
        self.firmware, self.version = firmware, version
        return firmware

    async def read_now(self):
        """Latch and read every scaler slot now; call with self.lock and board_lock(self.host) held.

        Returns {slot: (previous sample or None, sample, previous read time, read time)}.
        """
        try:
            firmware = await self.identify()
            channels = []
            samples = {}
            frames = {}
            readings = {}
            scaler_time = time()
            for slot in self.slots():
                sample = await driver.read_scaler(self.host, slot, firmware)
                read_at = time()
                previous = self.previous.get(slot)
                rates = driver.channel_rates(previous, sample)
                frames[slot] = {"frame": sample[0], "delta": driver.frame_delta(previous, sample)}
                first = 32 if slot == "low" else 0
                channels.extend({"channel": i, "slot": slot, "count": count, "rate": rate}
                                for i, (count, rate) in enumerate(zip(sample[2], rates), first))
                samples[slot] = sample
                readings[slot] = (previous, sample, self.slot_times.get(slot), read_at)
                self.slot_times[slot] = read_at
            self.previous, self.channels, self.scaler_frames = samples, channels, frames
            self.scaler_time = scaler_time if channels else None
            self.hbf_state = await driver.read_hbf_state(self.host)
            if self.xadc_at is None or monotonic() - self.xadc_at >= XADC_INTERVAL:
                self.xadc_at = monotonic()
                xadc_time = time()
                self.xadc = await driver.read_xadc(self.host, [slot for slot in self.slots() if slot != "main"])
                self.xadc_time = xadc_time
            self.error = ""
            return readings
        except ConnectionError as exc:
            self.previous.clear()
            self.channels = []
            self.scaler_frames = {}
            self.hbf_state = None
            self.xadc, self.xadc_at = None, None
            self.error = str(exc)
            raise

    def legacy_scaler_payload(self, readings):
        """The layout of metis_fastapi's /scaler/read/data, keyed "<host>-<index>"."""
        payload = {}
        for slot, (previous, sample, previous_at, read_at) in readings.items():
            frame, _, counts = sample
            entry = {"data": list(counts), "hbfn": frame, "ts": read_at,
                     "diff": [0] * len(counts), "diffHbfn": 0, "diffTs": 0}
            if previous is not None and previous_at is not None:
                entry["diff"] = [(count - old) % driver.COUNTER_MODULUS for old, count in zip(previous[2], counts)]
                entry["diffHbfn"] = (frame - previous[0]) % driver.FRAME_MODULUS
                entry["diffTs"] = read_at - previous_at
            payload[f"{self.host}-{1 if slot == 'low' else 0}"] = entry
        return payload

    async def initialize(self):
        async with self.lock, board_lock(self.host):
            self.job = {**self.job, "state": "running"}
            try:
                firmware, _ = await driver.get_version(self.host)
                if firmware != driver.HRTDC:
                    raise ConnectionError("接続先が Str-HRTDC ではありません")
                slots = ["up", "low"] if self.mezzanine == "both" else [self.mezzanine]
                results = await driver.initialize(self.host, slots)
                success = all(result["ddr"] and result["lut"] for result in results.values())
                self.job = {**self.job, "state": "succeeded" if success else "failed", "slots": results}
            except ConnectionError as exc:
                self.job = {**self.job, "state": "failed", "error": str(exc)}
            finally:
                self.previous.clear()
                self.channels = []
                self.scaler_frames = {}
                self.mask = None

    async def ready_for_config(self):
        """Know the board's TDC type before its registers are read or written."""
        async with self.lock, board_lock(self.host):
            try:
                await self.identify()
                self.error = ""
            except ConnectionError as exc:
                self.error = str(exc)
                raise

    async def read_config(self):
        """Current values of the bulk configuration items, read from the board now."""
        result = {"device": self.settings(), "channels": {}, "job": self.job, "error": ""}
        if not self.host:
            return {**result, "error": "接続先が設定されていません"}
        if self.busy():
            return {**result, "error": "HRTDC を初期化中です"}
        try:
            await self.ready_for_config()
            registers = (await self.operate("read_tdc_registers", {}))["tdc_registers"]
            mask = (await self.operate("read_mask", {}))["masked_channels"]
        except (ConnectionError, ValueError) as exc:
            return {**result, "error": str(exc)}
        for name, slots in registers.items():
            values = set(slots.values())
            # Upper and Lower normally hold the same value; show both when they do not.
            result["device"][name] = values.pop() if len(values) == 1 else slots
        result["device"]["mask"] = sorted(mask)
        return result

    def mask_channels(self):
        return [channel for first, _, _ in driver.mask_registers(self.slots(), self.main_inputs())
                for channel in range(first, first + 32)] if self.slots() else []

    def config_problems(self, items):
        """What this board's TDC type cannot take: HR-TDC and LR-TDC differ in ranges and channels."""
        slots, problems = self.slots(), []
        if not slots:
            return problems
        for name in driver.TDC_REGISTERS:
            if name in items:
                try:
                    driver.check_tdc_register(name, slots, items[name])
                except ValueError as exc:
                    problems.append(str(exc))
        mask, available = items.get("mask", []), self.mask_channels()
        if not isinstance(mask, list) or any(type(ch) is not int or ch not in available for ch in mask):
            problems.append(f"mask に書けるチャンネルは {available[0]}〜{available[-1]} です")
        return problems

    async def write_config(self, parameters):
        items, _ = self.config_changes(parameters)
        if parameters.get("validate"):
            return {"errors": self.config_problems(items)}
        connection = {"host": self.host, "mezzanine": self.mezzanine}
        wanted = {**connection, **{name: items[name] for name in connection if name in items}}
        if wanted != connection:
            await self.operate("configure", wanted)
        registers = [name for name in driver.TDC_REGISTERS if name in items]
        if registers or "mask" in items:
            if self.busy():
                raise ValueError("HRTDC を初期化中です")
            await self.ready_for_config()
            problems = self.config_problems(items)
            if problems:
                raise ValueError("、".join(problems))
        for name in registers:
            await self.operate("write_tdc_register", {"name": name, "value": items[name]})
        if "mask" in items:
            mask = items["mask"]
            await self.operate("apply_mask", {"mask": mask,
                                              "unmask": [ch for ch in self.mask_channels() if ch not in mask]})
        if "unsaved_channels" in items:
            await self.operate("set_unsaved_channels", {"channels": items["unsaved_channels"]})
        if "scaler_interval" in items:
            await self.operate("set_scaler_interval", {"seconds": items["scaler_interval"]})
        return {"written": list(items)}

    async def operate(self, name, parameters):
        if name == "read_config" and not parameters:
            return await self.read_config()
        if name == "write_config":
            return await self.write_config(parameters)
        if name == "initialize" and not parameters:
            if self.busy():
                return self.job
            if not self.host or self.firmware != driver.HRTDC or self.error:
                raise ValueError("応答している Str-HRTDC を指定してください")
            self.job = {"id": uuid4().hex, "state": "queued"}
            self.job_task = asyncio.create_task(self.initialize())
            return self.job

        if self.busy():
            raise ValueError("HRTDC を初期化中です")
        async with self.lock, board_lock(self.host):
            if self.busy():
                raise ValueError("HRTDC を初期化中です")
            if name == "configure" and set(parameters) == {"host", "mezzanine"}:
                if not isinstance(parameters["host"], str):
                    raise ValueError("IPv4 アドレスを指定してください")
                self.restore_settings({**self.settings(), **parameters})
                self.next_poll = 0
                self.scaler_frames = {}
                self.previous.clear()
                self.slot_times.clear()
                self.channels, self.firmware, self.version, self.mask = [], None, None, None
                self.hbf_state = None
                self.tdc_registers = None
                self.xadc, self.xadc_at = None, None
                self.error, self.job = "", None
                return self.settings()

            if name == "set_scaler_interval" and set(parameters) == {"seconds"}:
                seconds = parameters["seconds"]
                if type(seconds) not in (int, float) or not 1 <= seconds <= 60:
                    raise ValueError("更新周期は 1〜60 秒で指定してください")
                self.scaler_interval = seconds
                self.next_poll = min(self.next_poll, monotonic() + seconds)
                return self.settings()

            if name == "set_unsaved_channels" and set(parameters) == {"channels"}:
                channels = parameters["channels"]
                if not isinstance(channels, list) or any(type(ch) is not int or not 0 <= ch < 128 for ch in channels):
                    raise ValueError("チャンネルは 0〜127 の一覧で指定してください")
                self.unsaved_channels = sorted(set(channels))
                return self.settings()

            if name == "read_scalers" and not parameters:
                if not self.host:
                    raise ValueError("先に接続先を設定してください")
                readings = await self.read_now()
                if not readings:
                    raise ValueError("スケーラーを読める TDC ではありません")
                self.next_poll = monotonic() + self.scaler_interval
                return {"header": {"status": 0, "message": f"success for {self.host}"},
                        "payload": self.legacy_scaler_payload(readings)}

            if name == "set_hbf_state" and set(parameters) == {"on"}:
                if type(parameters["on"]) is not bool:
                    raise ValueError("on は true/false です")
                if not self.host:
                    raise ValueError("先に接続先を設定してください")
                try:
                    self.hbf_state = await driver.set_hbf_state(self.host, parameters["on"])
                except ConnectionError:
                    self.hbf_state = None
                    raise
                return {"hbf_state": self.hbf_state, "host": self.host}

            if name == "read_sync" and not parameters:
                if self.firmware not in driver.FIRMWARE or self.error:
                    raise ValueError("応答している AMANEQ を指定してください")
                return {"report": await driver.show_mikumari(self.host)}

            if (name == "read_tdc_registers" and not parameters) or (
                    name == "write_tdc_register" and set(parameters) == {"name", "value"}):
                slots = self.slots()
                if not slots or self.error:
                    raise ValueError("応答している TDC を指定してください")
                try:
                    firmware, _ = await driver.get_version(self.host)
                    if firmware != self.firmware:
                        raise ConnectionError("ファームウェアが変わりました")
                    if name == "write_tdc_register":
                        written = await driver.write_tdc_register(self.host, slots, parameters["name"],
                                                                  parameters["value"])
                        self.tdc_registers = {**(self.tdc_registers or {}), parameters["name"]: written}
                    else:
                        self.tdc_registers = await driver.read_tdc_registers(self.host, slots)
                except ConnectionError:
                    self.tdc_registers = None
                    raise
                return {"tdc_registers": self.tdc_registers}

            if (name == "read_mask" and not parameters) or (
                name == "set_mask" and set(parameters) == {"channels", "masked"}
            ) or (name == "set_mask_hex" and set(parameters) == {"first", "word"}) or (
                name == "apply_mask" and set(parameters) == {"mask", "unmask"}
            ):
                slots = self.slots()
                if not slots or self.error:
                    raise ValueError("応答している TDC を指定してください")
                channels, masked = parameters.get("channels", []), parameters.get("masked", False)
                available = {channel for first, _, _ in driver.mask_registers(slots, self.main_inputs())
                             for channel in range(first, first + 32)}
                unmask = parameters.get("unmask", [])
                if name == "apply_mask":
                    channels, masked = parameters["mask"], True
                if not isinstance(unmask, list):
                    raise ValueError("マスク解除対象はチャンネルの一覧で指定してください")
                targets = channels + unmask if isinstance(channels, list) else None
                if (not isinstance(targets, list) or len(targets) > len(available)
                    or any(type(channel) is not int or channel not in available for channel in targets)
                    or len(set(targets)) != len(targets) or type(masked) is not bool):
                    raise ValueError("TDC マスクの対象チャンネルまたはマスク状態が不正です")
                replacement = None
                if name == "set_mask_hex":
                    first, word = parameters["first"], parameters["word"]
                    if (type(first) is not int or first % 32 or first not in available
                        or type(word) is not int or not 0 <= word < 1 << 32):
                        raise ValueError("32 ch グループと 32 bit のマスク値を指定してください")
                    replacement = (first, word)
                try:
                    firmware, _ = await driver.get_version(self.host)
                    if firmware != self.firmware:
                        raise ConnectionError("ファームウェアが変わりました")
                    self.mask = await driver.update_mask(self.host, slots, channels, masked, replacement=replacement, inputs=self.main_inputs(),
                                                         unmask_channels=unmask)
                except ConnectionError:
                    self.mask = None
                    raise
                return {"masked_channels": self.mask}

        raise ValueError("未対応の AMANEQ 操作です")

    def history_kinds(self):
        return {
            "amaneq": "change", "amaneq/channels/*/count": "series", "amaneq/channels/*/rate": "series",
            "amaneq/scaler_frames": "series", "amaneq/xadc": "series",
            **{f"amaneq/channels/{channel}": "off" for channel in self.unsaved_channels}}

    def monitors(self):
        return {"amaneq": {**self.settings(), "firmware": driver.FIRMWARE.get(self.firmware),
                           "firmware_id": self.firmware, "version": self.version,
                           "online": self.firmware is not None and not self.error, "error": self.error,
                           "channels": self.channels, "scaler_frames": self.scaler_frames, "masked_channels": self.mask, "initialization": self.job,
                           "hbf_state": self.hbf_state, "tdc_registers": self.tdc_registers, "xadc": self.xadc,
                           "tdc_register_specs": self.register_specs()}}

    def read_times(self):
        times = {"amaneq/xadc": self.xadc_time,
                 **dict.fromkeys(("amaneq/channels", "amaneq/scaler_frames", "amaneq/hbf_state"), self.scaler_time)}
        return {name: at for name, at in times.items() if at is not None}

    def status(self):
        if self.firmware is None or self.error:
            return DeviceStatus.UNKNOWN
        if self.busy() or self.job and self.job["state"] == "failed":
            return DeviceStatus.WARNING
        return DeviceStatus.HEALTHY if self.firmware in driver.FIRMWARE else DeviceStatus.UNDEFINED


def create_device():
    return AmaneqDevice()
