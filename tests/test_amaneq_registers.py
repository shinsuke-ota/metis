"""AMANEQ TDC control registers and XADC readings against a simulated RBCP register file."""
import asyncio
from contextlib import contextmanager

import pytest

from devices.amaneq import driver
from devices.amaneq import plugin as amaneq_plugin


class FakeBoard:
    """Registers by (slot, address); multi-byte values are stored whole."""

    def __init__(self):
        self.registers = {}
        self.writes = []
        self.drp = {}

    async def read_register(self, address, width=1):
        if address == driver.XADC_BASE["dout"]:
            return self.drp[("base", self.registers.get(("base", driver.XADC_BASE["addr"]), 0))]
        return self.registers.get(("base", address), 0)

    async def write_register(self, address, value, width=1):
        self.writes.append(("base", address, value, width))
        self.registers[("base", address)] = value

    async def read_mzn_register(self, slot, address, width=1):
        if address == driver.XADC_MZN["dout"]:
            return self.drp[(slot, self.registers.get((slot, driver.XADC_MZN["addr"]), 0))]
        return self.registers.get((slot, address), 0)

    async def write_mzn_register(self, slot, address, value, width=1):
        self.writes.append((slot, address, value, width))
        if address != 0x20D0:  # kHbdUserReg is write-only: reads return nothing useful
            self.registers[(slot, address)] = value


@pytest.fixture
def board(monkeypatch):
    fake = FakeBoard()

    @contextmanager
    def connect(host):
        yield fake

    monkeypatch.setattr(driver, "connect", connect)
    return fake


def test_hrtdc_bypass_matches_write_mzn_register(board):
    # write_mzn_register 192.168.2.102 up 0x2050 0x2 1
    assert asyncio.run(driver.write_tdc_register("h", ["up"], "bypass", 0x2)) == {"up": 2}
    assert board.writes == [("up", 0x2050, 2, 1)]
    with pytest.raises(ValueError):
        asyncio.run(driver.write_tdc_register("h", ["up"], "bypass", 0x4))  # LACCP bit is LR-TDC only
    assert asyncio.run(driver.write_tdc_register("h", ["main"], "bypass", 0x4)) == {"main": 4}
    assert board.writes[-1] == ("base", 0x10400000, 4, 1)


def test_register_kinds(board):
    assert asyncio.run(driver.write_tdc_register("h", ["up", "low"], "tot_min", 0x3FFFFF)) == {"up": 0x3FFFFF, "low": 0x3FFFFF}
    assert board.writes[-1] == ("low", 0x2070, 0x3FFFFF, 3)
    with pytest.raises(ValueError):
        asyncio.run(driver.write_tdc_register("h", ["main"], "tot_min", 0x10000))  # 16 bit on LR-TDC
    with pytest.raises(ValueError):
        asyncio.run(driver.write_tdc_register("h", ["up"], "hbf_throttling", 0x3))  # not one of 1/2…1/16
    assert asyncio.run(driver.write_tdc_register("h", ["up"], "hbf_throttling", 0x8)) == {"up": 8}
    # Write-only: no read-back, the written value is reported.
    assert asyncio.run(driver.write_tdc_register("h", ["up"], "user_register", 0xBEEF)) == {"up": 0xBEEF}
    values = asyncio.run(driver.read_tdc_registers("h", ["up"]))
    assert "user_register" not in values and values["hbf_throttling"] == {"up": 8}
    assert values["tot_min"] == {"up": 0x3FFFFF}


def test_readback_mismatch_is_reported(board, monkeypatch):
    async def stuck(slot, address, width=1):
        return 0
    monkeypatch.setattr(board, "read_mzn_register", stuck)
    with pytest.raises(ConnectionError):
        asyncio.run(driver.write_tdc_register("h", ["up"], "self_recovery", 1))


def test_xadc_conversion_like_read_xadc(board):
    # raw codes are 12 bit values shifted left by 4, as XADC returns them
    board.drp = {("base", 0): 2700 << 4, ("base", 1): 1365 << 4, ("base", 2): 2457 << 4, ("up", 0): 2600 << 4}
    board.registers[("base", driver.XADC_BASE["status"])] = 0x2
    result = asyncio.run(driver.read_xadc("h", ["up"]))
    assert result["base"]["temperature"] == round(2700 * 503.975 / 4096 - 273.15, 2)
    assert result["base"]["vccint"] == round(3.0 * 1365 / 4096, 4) and result["base"]["alarms"] == ["temperature_alarm"]
    assert set(result["up"]) == {"temperature", "alarms"}


def test_plugin_operations_and_monitor(board, monkeypatch):
    async def get_version(host):
        return driver.HRTDC, "v1"

    async def read_scaler(host, slot, firmware=None):
        return 1, 1, [0] * 32

    async def read_hbf_state(host):
        return False

    monkeypatch.setattr(driver, "get_version", get_version)
    monkeypatch.setattr(driver, "read_scaler", read_scaler)
    monkeypatch.setattr(driver, "read_hbf_state", read_hbf_state)
    board.drp = {("base", 0): 2700 << 4, ("base", 1): 1365 << 4, ("base", 2): 2457 << 4, ("up", 0): 2600 << 4}
    device = amaneq_plugin.create_device()
    device.restore_settings({"host": "192.168.2.102", "mezzanine": "up"})
    asyncio.run(device.poll())
    monitor = device.monitors()["amaneq"]
    assert set(monitor["xadc"]) == {"base", "up"}
    assert monitor["tdc_register_specs"]["bypass"]["address"] == 0x2050
    assert [bit["name"] for bit in monitor["tdc_register_specs"]["bypass"]["bits"]] == ["tdc_delay", "pairing"]
    assert {sample["metric"] for sample in device.monitor_samples()} == {"temperature", "vccint", "vccaux"}
    result = asyncio.run(device.operate("write_tdc_register", {"name": "bypass", "value": 2}))
    assert result["tdc_registers"]["bypass"] == {"up": 2}
    result = asyncio.run(device.operate("read_tdc_registers", {}))
    assert result["tdc_registers"]["bypass"] == {"up": 2}


def test_write_config_checks_every_value_before_the_first_write(board, monkeypatch):
    async def get_version(host):
        return 0x60C4, "v1"  # Str-LRTDC: tot_max is 16 bit

    monkeypatch.setattr(driver, "get_version", get_version)
    device = amaneq_plugin.create_device()
    device.host = "192.0.2.1"
    changes = {"device": {"bypass": 2, "tot_max": 70000}}
    with pytest.raises(ValueError, match="tot_max"):
        asyncio.run(device.write_config(changes))
    assert board.writes == []
    assert len(asyncio.run(device.write_config({**changes, "validate": True}))["errors"]) == 1
    asyncio.run(device.write_config({"device": {"bypass": 2, "tot_max": 60000}}))
    assert ("base", 0x10400000, 2, 1) in board.writes
