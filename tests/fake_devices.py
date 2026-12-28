"""Fake AMANEQ and RPH-034 boards (RBCP over UDP) and a fake iCS2 crate, for end-to-end tests."""
import asyncio
import json
import socket
import threading
from struct import Struct

import websockets

HEADER = Struct("!BBBBI")


class RbcpServer:
    """Byte registers behind RBCP; subclasses override read_byte/write_byte."""

    def __init__(self, host, port):
        self.memory = {}
        self.writes = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((host, port))
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                packet, peer = self.sock.recvfrom(512)
            except OSError:
                return
            _, command, transaction, size, address = HEADER.unpack_from(packet)
            data = packet[HEADER.size:]
            if command == 0xC0:
                data = bytes(self.read_byte(address + index) for index in range(size))
            else:
                for index, byte in enumerate(data):
                    self.write_byte(address + index, byte)
            try:
                self.sock.sendto(HEADER.pack(0xFF, command | 0x08, transaction, size, address) + data, peer)
            except OSError:  # closed meanwhile
                return

    def read_byte(self, address):
        return self.memory.get(address, 0)

    def write_byte(self, address, byte):
        self.writes.append((address, byte))
        self.memory[address] = byte

    def close(self):
        self.sock.close()


class FakeAmaneq(RbcpServer):
    """Str-HRTDC with an Upper mezzanine. A user reset clears the mezzanine's registers."""

    def __init__(self, host):
        self.mezzanine = {}
        self.mezzanine_writes = []
        super().__init__(host, 4660)
        self.memory.update({0xE0120000: 0x80, 0xE0130000: 0xC4, 0xE0110000: 1})  # firmware 0xC480, version 1.0

    def read_byte(self, address):
        if address == 0x30100000:
            local = self.command_address
            if local == 0x8020:
                return 50  # scaler words: 18 system words + 32 channels
            if local == 0x2030:
                return 0xFF  # calibration LUT ready
            return self.mezzanine.get(local, 0)
        if address == 0x20400000:
            return 0xFF  # DDR aligned
        return super().read_byte(address)

    def write_byte(self, address, byte):
        super().write_byte(address, byte)
        if address == 0xE0000000:
            self.mezzanine.clear()
        if address == 0x31000000:  # execute the bridged command assembled at 0x30000000
            value, low, high, command = (self.memory.get(0x30000000 + index * 0x10000, 0) for index in range(4))
            self.command_address = high << 8 | low
            if command == 0x10:
                self.mezzanine[self.command_address] = value
                self.mezzanine_writes.append((self.command_address, value))


class FakeIcs2:
    """One module (serial 1234567) with two channels at line 0, address 0."""

    def __init__(self, password="secret"):
        self.password = password
        self.logins = []
        self.trip = {"0": "0", "1": "0"}
        self.sets = []
        started = threading.Event()

        async def main():
            self.loop, self.stop = asyncio.get_running_loop(), asyncio.Event()
            async with websockets.serve(self.serve, "127.0.0.1", 0) as server:
                self.port = server.sockets[0].getsockname()[1]
                started.set()
                await self.stop.wait()
        self.thread = threading.Thread(target=lambda: asyncio.run(main()), daemon=True)
        self.thread.start()
        started.wait(5)

    def items(self):
        yield "", "Status.serialNumber", "1234567", ""
        for channel in ("0", "1"):
            yield channel, "Control.voltageSet", "1.2", "kV"
            yield channel, "Control.currentSet", "100", "µA"
            yield channel, "Status.on", "0", ""
            yield channel, "Setup.delayedTripAction", self.trip[channel], ""

    async def serve(self, ws):
        async for raw in ws:
            message = json.loads(raw)
            if message["t"] == "login":
                ok = message["c"]["p"] == self.password
                self.logins.append(ok)
                await ws.send(json.dumps({"i": "session"} if ok else {"trigger": "false"}))
            elif message["t"] == "request" and message["c"][0]["c"] == "setItem":
                item = message["c"][0]["p"]
                self.sets.append((item["p"]["c"], item["i"], item["v"]))
                self.trip[item["p"]["c"]] = item["v"]
                await ws.send(json.dumps({"trigger": "true"}))
            elif message["t"] == "request":
                await ws.send(json.dumps({"t": "response", "c": [
                    {"e": "itemUpdated", "d": {"p": {"l": "0", "a": "0", "c": channel}, "i": name, "v": value, "u": unit}}
                    for channel, name, value, unit in self.items()]}))

    def close(self):
        self.loop.call_soon_threadsafe(self.stop.set)
        self.thread.join(5)
