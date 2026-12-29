"""Operating the RPH-034: limits, order of steps, read back, and what always works."""
import asyncio

import pytest

from devices.rph034.plugin import RPH034Device
from devices.rph034.rbcp import write_register
from tests.fake_devices import RbcpServer


class FakeRph034(RbcpServer):
    stuck = False  # writes have no effect
    no_control = False  # 0x05 and 0x0B-0x0F cannot be read

    def read_byte(self, address):
        if self.no_control and address in (0x05, *range(0x0B, 0x10)):
            raise OSError  # no answer: see serve()
        return super().read_byte(address)

    def serve(self):
        while self.sock.fileno() >= 0:
            try:
                super().serve()
            except OSError:
                pass

    def write_byte(self, address, byte):
        if self.stuck:
            self.writes.append((address, byte))
        else:
            super().write_byte(address, byte)

    def word(self, address):
        return self.read_byte(address) * 256 + self.read_byte(address + 1)


@pytest.fixture
def supply():
    fake = FakeRph034("127.0.0.1", 0)
    yield fake
    fake.close()


@pytest.fixture
def run(supply):
    device = RPH034Device()
    device.host, device.port = "127.0.0.1", supply.port

    def operate(name, **parameters):
        return asyncio.run(device.operate(name, parameters))
    operate.device = device
    return operate


def ready(run, channel=2):
    run("set_limits", channel=channel, voltage_max=1500, current_max=100)
    run("set_remote", value=True)


def test_raise_and_lower(supply, run):
    ready(run)
    run("set_current_limit", channel=2, value=80)
    run("set_ramp", channel=2, value=10)
    run("release_kill")
    assert run("set_voltage", channel=2, value=1400) == {"set_voltage": 1400}
    assert (supply.word(0x12), supply.word(0x22), supply.read_byte(0x0D), supply.read_byte(0x05)) == (1400, 80, 10, 1)
    asyncio.run(run.device.poll())
    state = run.device.monitors()["rph034"]
    assert (state["remote"], state["kill"], state["channels"][1]["ramp"]) == (1, 0, 10)
    assert state["channels"][1]["voltage_max"] == 1500
    run("off", channel=2)
    assert supply.word(0x12) == 0


@pytest.mark.parametrize("name, parameters, reason", [
    ("set_voltage", {"channel": 2, "value": 1501}, "許容値 1500"),
    ("set_voltage", {"channel": 1, "value": 1}, "先に保存"),
    ("set_voltage", {"channel": 2, "value": 3001}, "0〜3000"),
    ("set_voltage", {"channel": 2, "value": True}, "0〜3000"),
    ("set_voltage", {"channel": 2, "value": 10.5}, "0〜3000"),
    ("set_voltage", {"channel": 5, "value": 0}, "1〜4"),
    ("set_current_limit", {"channel": 2, "value": 101}, "許容値 100"),
    ("set_ramp", {"channel": 2, "value": 0}, "1〜255"),
    ("set_ramp", {"channel": 2, "value": 256}, "1〜255"),
    ("set_remote", {"value": 1}, "true"),
    ("set_limits", {"channel": 2, "voltage_max": 3001, "current_max": 1}, "0〜3000"),
])
def test_refused_without_writing(supply, run, name, parameters, reason):
    ready(run)
    supply.writes.clear()
    with pytest.raises(ValueError, match=reason):
        run(name, **parameters)
    assert supply.writes == []


def test_values_in_the_supply_are_checked_too(supply, run):
    ready(run)
    supply.memory[0x23] = 200  # current limit of CH 2 changed at the supply
    with pytest.raises(ValueError, match="電流上限 200"):
        run("set_voltage", channel=2, value=10)
    supply.memory.update({0x23: 50, 0x11: 30, 0x0B: 0x0F})  # CH 1 has a voltage but no limits
    for name, parameters in (("release_kill", {}), ("set_remote", {"value": True})):
        with pytest.raises(ValueError, match="CH 1"):
            run(name, **parameters)
    assert supply.memory[0x0B] == 0x0F
    run("off", channel=1)
    run("release_kill")
    assert supply.memory[0x0B] == 0


def test_remote_must_be_on_except_for_the_safe_steps(supply, run):
    run("set_limits", channel=2, voltage_max=1500, current_max=100)
    for name, parameters in (("set_voltage", {"channel": 2, "value": 5}), ("set_ramp", {"channel": 2, "value": 5}),
                             ("set_current_limit", {"channel": 2, "value": 5}), ("release_kill", {})):
        with pytest.raises(ValueError, match="リモート操作が OFF"):
            run(name, **parameters)
    assert supply.writes == []
    run("kill")
    run("set_voltage", channel=2, value=0)
    run("set_remote", value=False)
    assert supply.memory[0x0B] == 0x0F
    asyncio.run(run.device.poll())
    assert [c["output"] for c in run.device.monitors()["rph034"]["channels"]] == [False] * 4


def test_a_write_that_does_not_stick_is_an_error(supply, run):
    ready(run)
    supply.stuck = True
    supply.writes.clear()
    with pytest.raises(ConnectionError, match="読み戻されました"):
        run("set_voltage", channel=2, value=300)
    assert supply.writes == [(0x12, 1), (0x13, 44)]  # once, no retry
    assert not run.device.monitors()["rph034"]["online"]


def test_monitoring_goes_on_without_the_control_registers(supply, run):
    ready(run)
    supply.no_control = True
    asyncio.run(run.device.poll())
    state = run.device.monitors()["rph034"]
    assert state["online"] and state["remote"] is None and state["control_error"]
    with pytest.raises(ConnectionError, match="中止"):
        run("set_voltage", channel=2, value=5)
    run("off", channel=2)


@pytest.mark.parametrize("late", [False, True])
def test_read_back_decides_when_the_acknowledgement_is_missing_or_late(late):
    from threading import Thread
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))

    def serve():
        write, peer = sock.recvfrom(512)
        read, peer = sock.recvfrom(512)
        if late:
            sock.sendto(bytes([0xFF, 0x88]) + write[2:], peer)
        sock.sendto(bytes([0xFF, 0xC8]) + read[2:8] + write[8:], peer)
    thread = Thread(target=serve, daemon=True)
    thread.start()
    write_register("127.0.0.1", sock.getsockname()[1], 0x10, 500, 2)
    thread.join(5)
    sock.close()


def test_no_supply(run, supply):
    ready(run)
    supply.close()
    for name, parameters in (("set_voltage", {"channel": 2, "value": 5}), ("kill", {})):
        with pytest.raises(ConnectionError):
            run(name, **parameters)


def test_limits_are_kept_but_not_for_another_supply(run):
    ready(run)
    again = RPH034Device()
    again.restore_settings(run.device.settings())
    assert again.limits[1] == {"voltage_max": 1500, "current_max": 100}
    run("configure", host="127.0.0.1", port=4661)
    assert run.device.limits[1]["voltage_max"] == 1500
    run("configure", host="127.0.0.2", port=4660)
    assert run.device.limits[1]["voltage_max"] is None
