"""AMANEQ RBCP exchange, the bridged scaler read and the polling schedule."""
import asyncio
import socket
from struct import pack

import pytest

from devices.amaneq import driver
from devices.amaneq import plugin as amaneq_plugin
from tests.fake_devices import FakeAmaneq, HEADER


class ScalerAmaneq(FakeAmaneq):
    """Returns one latched scaler block through the bridge FIFO and counts the exchanges."""

    def __init__(self, host):
        self.block = pack("<50I", 1, 2, 3, *range(1000, 1047))
        self.fifo = []
        self.requests = []
        self.exchanges = 0
        super().__init__(host)

    def read_byte(self, address):
        self.exchanges += 1
        if address == 0x30100000 and self.command_address == 0x8030:
            return 0 if self.fifo else 1
        if address == 0x30100000 and 0x8100 <= self.command_address < 0x8110:
            return self.byte
        return super().read_byte(address)

    def write_byte(self, address, byte):
        self.exchanges += 1
        super().write_byte(address, byte)
        if address == 0x31000000 and self.memory[0x30030000] == 0x20:
            if self.command_address == 0x8010:
                self.fifo = list(self.block)
            if 0x8100 <= self.command_address < 0x8110:
                self.requests.append(self.command_address)
                self.byte = self.fifo.pop(0) if self.fifo else 0xEE


def test_mezzanine_scaler_read_writes_only_changed_bytes():
    board = ScalerAmaneq("127.0.0.41")
    try:
        frame, uptime, counts = asyncio.run(driver.read_scaler("127.0.0.41", "up"))
        assert (frame, uptime, counts) == (2, 3, tuple(range(1015, 1047)))
        assert board.requests == [0x8100, 0x8101, 0x8102, 0x8103] * 50
        assert board.exchanges < 800  # rewriting all four bytes every time takes over 1200
    finally:
        board.close()


def exchange_with(replies):
    """Read one register from a peer that answers with replies(request packet)."""
    async def run():
        ours, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
        with ours, peer:
            ours.setblocking(False)
            peer.setblocking(False)

            def answer():
                for reply in replies(peer.recv(512)):
                    peer.send(reply)
            loop = asyncio.get_running_loop()
            loop.add_reader(peer, answer)
            board = driver.Board(ours)
            try:
                return await board.read_register(0x1234)
            finally:
                board.close()
                loop.remove_reader(peer)
    return asyncio.run(run())


def ack(request, transaction=None, flag=0x08, data=b"\x2a"):
    head, command, number, size, address = HEADER.unpack_from(request)
    return HEADER.pack(head, command | flag, number if transaction is None else transaction, size, address) + data


def test_exchange_ignores_a_late_reply_of_another_transaction():
    assert exchange_with(lambda request: [ack(request, transaction=200, data=b"\x01"), ack(request)]) == 0x2A


@pytest.mark.parametrize("replies, message", [
    (lambda request: [], "タイムアウト"),
    (lambda request: [b"\xff"], "短すぎます"),
    (lambda request: [ack(request, flag=0x09)], "バスエラー"),
    (lambda request: [ack(request, data=b"")], "応答不一致"),
])
def test_exchange_reports_failures(replies, message):
    with pytest.raises(ConnectionError, match=message):
        exchange_with(replies)


@pytest.mark.parametrize("interval, expected", [(1, 300), (1.5, 200), (2, 150), (5, 60)])
def test_polls_keep_the_average_interval(monkeypatch, interval, expected):
    """The node's calls drift (1.003 s apart) and extra ones come in between."""
    now = [1000.0]
    monkeypatch.setattr(amaneq_plugin, "monotonic", lambda: now[0])
    polls = []

    async def run():
        device = amaneq_plugin.AmaneqDevice()
        device.host, device.scaler_interval = "h", interval

        async def poll():
            polls.append(now[0])
        device.poll = poll
        for _ in range(299):
            for step in (0, 0.2):
                now[0] += step
                device.tick()
                await asyncio.sleep(0)
                await asyncio.sleep(0)
            now[0] += 0.803
    asyncio.run(run())
    assert abs(len(polls) - expected) <= 2
    assert min(b - a for a, b in zip(polls, polls[1:])) >= interval - 0.751
