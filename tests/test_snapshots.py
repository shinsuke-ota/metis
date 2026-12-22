"""Scaler snapshots: AMANEQ read_scalers format and NestDAQ recording at run stages."""
import asyncio
import json

import pytest

from devices.amaneq import driver
from devices.amaneq import plugin as amaneq_plugin
from devices.nestdaq import plugin as nestdaq_plugin
from devices.nestdaq import snapshots


def test_amaneq_read_scalers_uses_the_metis_fastapi_layout(monkeypatch):
    samples = iter([(100, 10, [5] * 32), (200, 20, [7] * 32), (2132, 30, [5 + 1066] + [5] * 31),
                    (2224, 40, [2] * 32)])

    async def get_version(host):
        return driver.HRTDC, "v1"

    async def read_scaler(host, slot):
        return next(samples)

    monkeypatch.setattr(driver, "get_version", get_version)
    monkeypatch.setattr(driver, "read_scaler", read_scaler)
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
