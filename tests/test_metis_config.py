"""metis_config.py: the settings file, and register/check/apply against real nodes and fake devices."""
import json

import pytest

import metis_config
from metis_config import ConfigError, load
from tests.fake_devices import FakeAmaneq, FakeIcs2, RbcpServer
from tests.test_tree import http, nodes  # noqa: F401 (fixture)


def test_ranges_numbers_and_later_entries_win():
    _, devices = load("""
- target: TDC:tdc[001-100]
  plugin: amaneq
  set: {host: "192.0.2.{n}", bypass: 2}
- target: TDC:tdc002
  set:
    bypass: 0
    mask: [3, 17]
- target: HV:hv1
  channels:
    1234567/0-15: {voltage_max: 1500}
    1234567/3: {voltage_max: 900}
""")
    assert len(devices) == 101
    assert devices["TDC:tdc100"] == {"plugin": "amaneq", "device": {"host": "192.0.2.100", "bypass": 2}, "channels": {}}
    assert devices["TDC:tdc002"]["device"] == {"host": "192.0.2.2", "bypass": 0, "mask": [3, 17]}
    channels = devices["HV:hv1"]["channels"]
    assert len(channels) == 16 and channels["1234567/3"] == {"voltage_max": 900}


def test_json_from_a_script_is_the_same_format():
    entries = [{"target": f"LV:rph{i}", "plugin": "rph034", "set": {"host": f"192.0.2.{i}"}} for i in (1, 2)]
    assert list(load(json.dumps(entries))[1]) == ["LV:rph1", "LV:rph2"]


@pytest.mark.parametrize("text, message", [
    ("- target: A:b\n  set: {x: 1, x: 2}", "重複"),
    ("- target: A:b[3-1]", "範囲"),
    ("- target: A:b\n  set: {host: '192.0.2.{n}'}", "{n}"),
    ("- target: A:b\n  set: {password: '${METIS_NO_SUCH_VARIABLE}'}", "環境変数"),
    ("- target: A:b\n  settings: {}", "settings"),
    ("- target: A\n  plugin: amaneq", "plugin"),
    ("target: A:b", "一覧"),
])
def test_mistakes_in_the_file_are_named(text, message):
    with pytest.raises(ConfigError, match=message.replace("{", r"\{")):
        load(text)


def test_values_are_checked_against_the_declaration():
    declared = {"n": {"type": "integer", "maximum": 7}, "current": {"type": ["number", "null"]},
                "host": {"type": "string", "format": "ipv4"}, "password": {"type": "string", "writeOnly": True}}
    values = {"current": "1e-4", "n": 7, "host": "192.0.2.1"}
    assert metis_config.check_values(values, declared) == [] and values["current"] == 1e-4
    errors = metis_config.check_values({"n": 8, "host": "192.0.2.300", "password": 1234, "m": 1}, declared)
    assert [error.split(":")[0].split(" ")[0] for error in errors] == ["n", "host", "password", "m"]
    assert "1234" not in "".join(errors)


@pytest.fixture
def run(tmp_path, capsys):
    def run(command, text, root, *options):
        path = tmp_path / "settings.yaml"
        path.write_text(text, encoding="utf-8")
        code = metis_config.main([command, str(path), "--url", root.url, "--yes", *options])
        captured = capsys.readouterr()
        return code, captured.out + captured.err
    return run


def read(root, device_id):
    status, body = http("POST", f"{root.url}/api/devices/{device_id}/operations", {"operation": "read_config"})
    assert status == 200, body
    return body


def test_three_kinds_of_device_through_the_root(nodes, run, monkeypatch):  # noqa: F811
    root = nodes("ROOT", node_id="ROOT")
    tdc, hv, lv = nodes("TDC"), nodes("HV"), nodes("LV")
    boards = {name: FakeAmaneq(name) for name in ("127.0.0.11", "127.0.0.12")}
    crate, supply = FakeIcs2(), RbcpServer("127.0.0.1", 0)
    monkeypatch.setenv("HV_PASSWORD", "secret")
    text = "".join(f"""
- target: {name}
  url: {node.url}
  set: {{parent_ws: "{root.ws}"}}""" for name, node in (("TDC", tdc), ("HV", hv), ("LV", lv))) + f"""
- target: TDC:tdc[01-02]
  plugin: amaneq
  set: {{host: "127.0.0.1{{n}}", bypass: 2, tot_max: 70000, user_register: 5, mask: []}}
- target: TDC:tdc02
  set: {{mask: [3, 17]}}
- target: HV:hv1
  plugin: iseg
  set: {{url: "ws://127.0.0.1:{crate.port}", username: admin, password: "${{HV_PASSWORD}}", lines: ["0"]}}
  channels:
    1234567/0-1: {{group: MWDC, voltage_min: 0, voltage_max: 1500, trip_action: 2, voltage: 1200}}
- target: LV:rph1
  plugin: rph034
  set: {{host: 127.0.0.1, port: {supply.port}}}
  channels:
    1-4: {{label: PMT}}
"""
    try:
        code, output = run("check", text, root)
        assert code == 1 and "登録されていません" in output

        code, output = run("register", text, root)
        assert code == 0, output
        assert "4 台" in output
        code, output = run("register", text, root)
        assert code == 0 and "変更はありません" in output

        # Not configured yet: only the connection is compared, and check writes nothing.
        code, output = run("check", text, root)
        assert code == 1 and "TDC:tdc01  host: \"\" → 127.0.0.11" in output and "bypass" not in output
        assert not any(board.mezzanine_writes for board in boards.values())

        code, output = run("apply", text, root)
        assert code == 0, output
        assert "4 台: 設定どおり 4" in output
        upper = boards["127.0.0.12"].mezzanine
        assert upper[0x2050] == 2 and [upper[0x2080 + i] for i in range(3)] == [0x70, 0x11, 0x01]
        assert [upper.get(0x2040 + i, 0) for i in range(4)] == [1 << 3, 0, 1 << 1, 0]
        assert crate.trip == {"0": "2", "1": "2"}
        state = read(root, "HV:hv1")
        assert state["channels"]["1234567/1"]["voltage_max"] == 1500 and "secret" not in json.dumps(state)

        code, output = run("check", text, root)
        assert code == 0, output
        assert "user_register: 読み戻せない" in output and "password: 読み戻せない" in output

        # Applying again writes only what cannot be read back.
        boards["127.0.0.12"].mezzanine_writes.clear()
        crate.sets.clear()
        assert run("apply", text, root)[0] == 0
        registers = {address for address, _ in boards["127.0.0.12"].mezzanine_writes if 0x2040 <= address < 0x2100}
        assert registers == {0x20D0, 0x20D1} and crate.sets == []

        # Someone changes a register by hand: only that is reported and written back.
        assert http("POST", f"{root.url}/api/devices/TDC:tdc01/operations", {
            "operation": "write_tdc_register", "parameters": {"name": "bypass", "value": 0}})[0] == 200
        code, output = run("check", text, root)
        assert code == 1 and "TDC:tdc01  bypass: 0 → 2" in output and "違いあり 1" in output
        assert run("apply", text, root, "--only", "TDC:*")[0] == 0

        # Initialization resets the registers; they are written again afterwards.
        code, output = run("apply", text, root, "--only", "TDC:tdc02", "--initialize")
        assert code == 0, output
        assert (0xE0000000, 0) in boards["127.0.0.12"].writes and boards["127.0.0.12"].mezzanine[0x2050] == 2

        # The HV setpoint is compared but never written.
        code, output = run("apply", text.replace("voltage: 1200", "voltage: 1300"), root)
        assert code == 1 and "voltage: 1200.0 → 1300（照合のみ）" in output and crate.sets == []
        status, _ = http("POST", f"{root.url}/api/devices/HV:hv1/operations", {
            "operation": "write_config", "parameters": {"channels": {"1234567/0": {"voltage": 1300}}}})
        assert status in (400, 503)

        # A wrong value stops everything before any device is written.
        boards["127.0.0.11"].mezzanine_writes.clear()
        code, output = run("apply", text.replace("bypass: 2", "bypass: 9"), root)
        assert code == 2 and "TDC:tdc01: bypass: 9" in output
        assert not any(0x2040 <= address < 0x2100 for address, _ in boards["127.0.0.11"].mezzanine_writes)

        # So does a value the schema allows but this board's TDC type (HR-TDC) cannot take.
        for change in (("bypass: 2", "bypass: 6"), ("mask: []", "mask: [40]")):
            code, output = run("apply", text.replace(*change), root)
            assert code == 2 and "TDC:tdc01: " in output and "書けない値" in output, output
        code, output = run("apply", text.replace("voltage_min: 0", "voltage_min: 2000"), root)
        assert code == 2 and "HV:hv1: 1234567/0" in output
        assert not any(0x2040 <= address < 0x2100 for address, _ in boards["127.0.0.11"].mezzanine_writes)

        # The crate's password was changed: nothing can be read until the new one is applied.
        crate.password = "secret2"
        code, output = run("check", text, root, "--only", "HV:*")
        assert code == 1 and "✗ HV:hv1" in output
        monkeypatch.setenv("HV_PASSWORD", "secret2")
        code, output = run("apply", text, root, "--only", "HV:*")
        assert code == 0, output

        # One dead board does not stop the others.
        boards["127.0.0.11"].close()
        code, output = run("apply", text.replace("tot_max: 70000", "tot_max: 60000"), root)
        assert code == 1 and "✗ TDC:tdc01" in output and "設定どおり 3" in output, output
        assert boards["127.0.0.12"].mezzanine[0x2081] == 0xEA

        log = json.dumps(http("GET", root.url + "/api/operation-log?limit=1000")[1])
        assert "write_config" in log and "secret" not in log
    finally:
        for fake in (*boards.values(), crate, supply):
            fake.close()


def test_register_refuses_another_node_and_a_second_kind(nodes, run):  # noqa: F811
    node = nodes("TDC", node_id="TDC", device_plugin="amaneq", device_instances=["old"])
    text = f"- target: TDC\n  url: {node.url}\n- target: TDC:rph1\n  plugin: rph034\n"
    code, output = run("register", text, node)
    assert code == 2 and "1種類" in output
    code, output = run("register", text.replace("target: TDC", "target: HV"), node)
    assert code == 2 and "別のノード" in output
    code, output = run("register", text.replace("rph1", "new").replace("rph034", "amaneq"), node)
    assert code == 0, output
    assert set(node.devices()) == {"TDC:old", "TDC:new"}


def test_items_lists_what_can_be_written(capsys):
    assert metis_config.main(["items"]) == 0
    output = capsys.readouterr().out
    assert all(f"■ {name}" in output for name in ("amaneq", "iseg", "rph034"))
    lines = output.splitlines()
    bypass = next(index for index, line in enumerate(lines) if line.split()[:2] == ["bypass", "0-7"])
    assert lines[bypass + 1].strip() == "1 = TDC delay"
    assert output.index("照合だけの項目") < output.index("設定電圧（V）")
    assert metis_config.main(["items", "clock"]) == 2
