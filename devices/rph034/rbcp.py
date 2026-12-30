"""RBCP register access for the RPH-034 controller."""
import socket
from struct import Struct

HEADER = Struct("!BBBBI")
SET_VOLTAGE = 0x10
CURRENT_LIMIT = 0x20
REGISTERS = {"set_voltage": SET_VOLTAGE, "voltage": 0x18, "current_limit": CURRENT_LIMIT, "current": 0x30}
REMOTE = 0x05  # 1: remote control on
KILL = 0x0b  # 0: released, KILL_ALL: all channels. Whether each bit is one channel is not confirmed.
KILL_ALL = 0x0f
RAMP = 0x0c  # one byte per channel; the unit is not known


def exchange(sock, command, transaction, address, size, payload=b""):
    sock.send(HEADER.pack(0xff, command, transaction, size, address) + payload)
    reply = sock.recv(512)
    while len(reply) >= HEADER.size and reply[2] != transaction:  # a late answer to an earlier request
        reply = sock.recv(512)
    if len(reply) < HEADER.size:
        raise OSError("RBCP 応答が短すぎます")
    version, flags, received_id, length, received_address = HEADER.unpack_from(reply)
    data = reply[HEADER.size:]
    if (version, flags, received_id, length, received_address) != (
        0xff, command | 0x08, transaction, size, address
    ):
        raise OSError("RBCP 応答が要求と一致しないか、バスエラーです")
    if command == 0xc0 and len(data) != size:
        raise OSError("RBCP 読み出しデータ長が一致しません")
    if command == 0x80 and data not in (b"", payload):
        raise OSError("RBCP 書き込み応答のデータが一致しません")
    return data


def read_channels(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(.25)
        sock.connect((host, port))
        return [
            {key: int.from_bytes(exchange(sock, 0xc0, index * 4 + channel, address + 2 * channel, 2), "big")
             for index, (key, address) in enumerate(REGISTERS.items())}
            for channel in range(4)
        ]


def read_control(host, port):
    """Remote control, kill and the ramp of each channel."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(.25)
        sock.connect((host, port))
        remote = exchange(sock, 0xc0, 0, REMOTE, 1)[0]
        kill, *ramps = exchange(sock, 0xc0, 1, KILL, 5)
        return {"remote": remote, "kill": kill, "ramps": ramps}


def write_register(host, port, address, value, size=1):
    """Write once and read back: what the register holds afterwards decides, not the acknowledgement."""
    data = value.to_bytes(size, "big")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(.5)
        sock.connect((host, port))
        try:
            exchange(sock, 0x80, 0, address, size, data)
        except TimeoutError:
            pass
        found = exchange(sock, 0xc0, 1, address, size)
        if found != data:
            raise OSError(f"書いた値 {value} に対して {int.from_bytes(found, 'big')} が読み戻されました")
