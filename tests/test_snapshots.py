"""Scaler snapshots: AMANEQ read_scalers format and NestDAQ recording at run stages."""
import asyncio
import json

import pytest

from devices.amaneq import driver
from devices.amaneq import plugin as amaneq_plugin
from devices.nestdaq import plugin as nestdaq_plugin
from devices.nestdaq import snapshots


async def fake_xadc(host, slots=()):
    return {"base": {"temperature": 45.0, "vccint": 1.0, "vccaux": 1.8, "alarms": []}}


def test_amaneq_read_scalers_uses_the_metis_fastapi_layout(monkeypatch):
    samples = iter([(100, 10, [5] * 32), (200, 20, [7] * 32), (2132, 30, [5 + 1066] + [5] * 31),
                    (2224, 40, [2] * 32)])

    async def get_version(host):
        return driver.HRTDC, "v1"

    async def read_scaler(host, slot, firmware=None):
        return next(samples)

    monkeypatch.setattr(driver, "get_version", get_version)
    async def read_hbf_state(host):
        return True

    monkeypatch.setattr(driver, "read_scaler", read_scaler)
    monkeypatch.setattr(driver, "read_hbf_state", read_hbf_state)
    monkeypatch.setattr(driver, "read_xadc", fake_xadc)
    device = amaneq_plugin.create_device()
    device.restore_settings({"host": "192.168.2.169", "mezzanine": "both"})

    first = asyncio.run(device.operate("read_scalers", {}))
    assert first["header"] == {"status": 0, "message": "success for 192.168.2.169"}
    assert set(first["payload"]) == {"192.168.2.169-0", "192.168.2.169-1"}
    up = first["payload"]["192.168.2.169-0"]
    assert up["data"] == [5] * 32 and up["hbfn"] == 100 and up["diff"] == [0] * 32 and up["diffTs"] == 0

    second = asyncio.run(device.operate("read_scalers", {}))
    up = second["payload"]["192.168.2.169-0"]
    assert up["diff"][0] == 1066 and up["diff"][1] == 0 and up["diffHbfn"] == 2032 and up["diffTs"] > 0
    low = second["payload"]["192.168.2.169-1"]
    assert low["diff"][0] == (2 - 7) % (1 << 32)  # counters wrap at 32 bits


def test_nestdaq_records_snapshots_in_database_and_files(tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))
    device = nestdaq_plugin.create_device()
    calls = []

    async def request(device_id, operation, parameters, timeout=None):
        calls.append((device_id, operation))
        if device_id == "Akeno:broken":
            raise ConnectionError("device disconnected")
        return {"header": {"status": 0, "message": "success"},
                "payload": {f"{device_id}-0": {"data": [1, 2], "hbfn": 3, "ts": 4.0}}}

    device.bind_device_request(request)
    out = tmp_path / "scrdata"
    out.mkdir()

    async def scenario():
        await device.op_configure({"snapshot_devices": ["Akeno:amaneq"], "snapshot_dir": str(out),
                                   "snapshot_stages": ["pre_start", "post_stop"]})
        assert await device.take_snapshot("pre_start", "1016") == ""
        assert await device.take_snapshot("post_start", "1016") == ""  # stage not selected: skipped
        await device.op_configure({"snapshot_devices": ["Akeno:amaneq", "Akeno:broken"]})
        error = await device.take_snapshot("post_stop", "1016")
        assert "Akeno:broken: device disconnected" in error
        return await device.op_list_snapshots({"run_number": 1016})
    listed = asyncio.run(scenario())

    assert calls == [("Akeno:amaneq", "read_scalers"), ("Akeno:amaneq", "read_scalers"),
                     ("Akeno:broken", "read_scalers")]
    files = sorted(path.name for path in out.iterdir())
    assert len(files) == 2 and files[0].startswith("scaler.txt.run001016.p")
    assert {name.split(".")[3] for name in files} == {"pre_start", "post_stop"}
    pre = json.loads((out / next(name for name in files if ".pre_start." in name)).read_text())
    assert pre == {"header": {"status": 0, "message": "success for Akeno:amaneq"},
                   "payload": {"Akeno:amaneq-0": {"data": [1, 2], "hbfn": 3, "ts": 4.0}}}
    records = listed["snapshots"]
    assert [entry["stage"] for entry in records] == ["post_stop", "pre_start"]
    assert records[0]["status"] == -1 and records[0]["content"]["payload"]  # partial data kept
    assert device.monitors()["nestdaq"]["recent_snapshots"][0]["stage"] == "post_stop"


def test_snapshot_settings_are_validated(tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))
    device = nestdaq_plugin.create_device()
    for bad in ({"snapshot_devices": ["no-colon"]}, {"snapshot_dir": "relative"},
                {"snapshot_dir": str(tmp_path / "missing")}, {"snapshot_stages": ["never"]}):
        with pytest.raises(ValueError):
            asyncio.run(device.op_configure(bad))
    assert snapshots.file_name(None, "manual", __import__("datetime").datetime(2026, 1, 2, 3, 4, 5)) == \
        "scaler.txt.rununknown.manual.20260102_030405"


def test_amaneq_heartbeat_frame_state(monkeypatch):
    register = {"value": 0}

    async def get_version(host):
        return 0xF000, "1.0"  # MikumariClock-Root: no scalers, but frames are switched here

    async def set_hbf_state(host, on):
        register["value"] = int(on)
        return on

    async def read_hbf_state(host):
        return bool(register["value"])

    async def read_scaler(host, slot, firmware=None):
        assert slot == "main" and firmware == 0xF000
        return 10, 10, list(range(64))

    monkeypatch.setattr(driver, "read_scaler", read_scaler)
    monkeypatch.setattr(driver, "get_version", get_version)
    monkeypatch.setattr(driver, "set_hbf_state", set_hbf_state)
    monkeypatch.setattr(driver, "read_hbf_state", read_hbf_state)
    monkeypatch.setattr(driver, "read_xadc", fake_xadc)
    device = amaneq_plugin.create_device()
    device.restore_settings({"host": "192.168.10.16", "mezzanine": "up"})
    asyncio.run(device.poll())
    assert device.monitors()["amaneq"]["firmware"] == "MikumariClock-Root"
    assert device.monitors()["amaneq"]["hbf_state"] is False and device.status() == "healthy"
    # The clock root has Str-LRTDC's scaler and TDC with 64 main inputs and no HRTDC mezzanine.
    assert [c["channel"] for c in device.monitors()["amaneq"]["channels"]] == list(range(64))
    assert [first for first, _, _ in driver.mask_registers(device.slots(), device.main_inputs())] == [0, 32]
    assert asyncio.run(device.operate("set_hbf_state", {"on": True})) == {"hbf_state": True, "host": "192.168.10.16"}
    assert register["value"] == 1 and device.monitors()["amaneq"]["hbf_state"] is True
    with pytest.raises(ValueError):
        asyncio.run(device.operate("set_hbf_state", {"on": 1}))


def test_amaneq_driver_writes_kaddrhbfstate(monkeypatch):
    writes, reads = [], iter([1, 0])

    class Board:
        async def write_register(self, address, value, width=1):
            writes.append((address, value))

        async def read_register(self, address, width=1):
            return next(reads)

    from contextlib import contextmanager

    @contextmanager
    def connect(host):
        yield Board()

    monkeypatch.setattr(driver, "connect", connect)
    assert asyncio.run(driver.set_hbf_state("h", True)) is True
    with pytest.raises(ConnectionError):
        asyncio.run(driver.set_hbf_state("h", True))  # read back 0
    assert writes == [(0x00B00000, 1), (0x00B00000, 1)]


def test_nestdaq_switches_heartbeat_frames_through_the_node(tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))
    device = nestdaq_plugin.create_device()
    calls = []

    async def request(device_id, operation, parameters, timeout=None):
        calls.append((device_id, operation, parameters))
        return {"hbf_state": parameters["on"]}

    device.bind_device_request(request)

    async def scenario():
        await device.op_configure({"hbf_devices": ["RCNP:clockroot", "RCNP:clockroot"]})
        assert device.hbf_devices == ["RCNP:clockroot"]
        assert await device.set_hbf(True) == "" and await device.set_hbf(False) == ""
    asyncio.run(scenario())
    assert calls == [("RCNP:clockroot", "set_hbf_state", {"on": True}),
                     ("RCNP:clockroot", "set_hbf_state", {"on": False})]


def test_board_access_is_serialised_across_instances_of_the_same_board(monkeypatch):
    active, overlaps, order = [0], [], []

    async def guarded(label, result):
        active[0] += 1
        overlaps.append(active[0])
        order.append(label)
        await asyncio.sleep(0.05)
        active[0] -= 1
        return result

    async def get_version(host):
        return await guarded("version", (driver.HRTDC, "v1"))

    async def read_scaler(host, slot, firmware=None):
        return await guarded("scaler", (1, 1, [0] * 32))

    async def read_hbf_state(host):
        return await guarded("hbf-read", False)

    async def set_hbf_state(host, on):
        return await guarded("hbf-set", on)

    for name, function in (("get_version", get_version), ("read_scaler", read_scaler), ("read_xadc", fake_xadc),
                           ("read_hbf_state", read_hbf_state), ("set_hbf_state", set_hbf_state)):
        monkeypatch.setattr(driver, name, function)
    scalers, root = amaneq_plugin.create_device(), amaneq_plugin.create_device()
    scalers.restore_settings({"host": "192.168.10.16", "mezzanine": "up"})
    root.restore_settings({"host": "192.168.10.16", "mezzanine": "up"})

    async def scenario():
        amaneq_plugin.BOARD_LOCKS.clear()
        await asyncio.gather(scalers.poll(), root.operate("set_hbf_state", {"on": True}),
                             scalers.operate("read_scalers", {}))
    asyncio.run(scenario())
    assert max(overlaps) == 1  # never two RBCP sequences on the board at once
    first_poll = order[:order.index("hbf-read") + 1]
    assert first_poll == ["version", "scaler", "hbf-read"]  # the latch-and-read sequence was not split


def test_main_board_scaler_size_by_firmware(monkeypatch):
    sizes = {}

    class Board(driver.Board):
        def __init__(self, words):
            self.words = words

        async def read_register(self, address, width=1):
            return self.words

    async def latch(*args):
        return None

    async def exchange(self, command, address, size, payload=b""):
        return bytes(size)

    monkeypatch.setattr(Board, "_latch", lambda self, *args: latch())
    monkeypatch.setattr(Board, "exchange", exchange)
    with pytest.raises(ConnectionError):
        asyncio.run(Board(18 + 64).read_scr(128))  # Str-LRTDC expects 128 channels
    frame, _, counts = asyncio.run(Board(18 + 64).read_scr(None))  # clock root: whatever kAddrNumCh says
    assert len(counts) == 64
    with pytest.raises(ConnectionError):
        asyncio.run(Board(18).read_scr(None))
