"""Secrets sent with operations never appear in the operation log."""
import json
import sqlite3

import operation_log
from tests.test_tree import NodeProcess, http


def test_redact_by_name_schema_and_url():
    schema = {"type": "object", "properties": {"url": {"type": "string"}, "code": {"type": "string", "writeOnly": True}}}
    hidden = operation_log.write_only(schema)
    assert hidden == {"code"}
    clean = operation_log.redact({"url": "wss://ics2:8080", "code": "1234", "password": "pw", "username": "admin",
                                  "registry_url": "redis://:s3cret@127.0.0.1:6379/0",
                                  "processes": [{"env": {"API_TOKEN": "t", "PATH": "/bin"}}], "empty_password": ""},
                                 hidden)
    assert clean == {"url": "wss://ics2:8080", "code": "***", "password": "***", "username": "admin",
                     "registry_url": "redis://:***@127.0.0.1:6379/0",
                     "processes": [{"env": {"API_TOKEN": "***", "PATH": "/bin"}}], "empty_password": ""}
    assert operation_log.mask_text("connect wss://u:p@h/x and tcp://h:1") == "connect wss://u:***@h/x and tcp://h:1"


def test_iseg_password_is_not_logged_and_old_entries_are_scrubbed(tmp_path):
    node = NodeProcess(tmp_path, "N")
    try:
        node.configure(node_id="N", device_plugin="iseg", device_instances=["hv"])
        status, _ = http("POST", node.url + "/api/devices/N:hv/operations",
                         {"operation": "configure", "parameters": {"url": "ws://127.0.0.1:9", "username": "admin",
                                                                   "password": "Hunter2!", "lines": ["0"]}})
        assert status == 200
        log = http("GET", node.url + "/api/operation-log?limit=10")[1]
        entry = next(item for item in log if item["operation"] == "configure")
        assert entry["parameters"]["password"] == "***" and entry["parameters"]["username"] == "admin"
    finally:
        node.stop()
    # The plugin's own settings keep the password (it needs it to log in); the log table does not.
    with sqlite3.connect(tmp_path / "N" / "node.sqlite3") as db:
        rows = db.execute("SELECT parameters, detail FROM operation_log").fetchall()
    assert rows and not any("Hunter2!" in text for row in rows for text in row)

    # An entry written before this fix: hidden from the API at once, removed from the file by scrub().
    old = tmp_path / "old.sqlite3"
    with sqlite3.connect(old) as db:
        db.executescript(operation_log.SCHEMA)
        db.execute("INSERT INTO operation_log (at, kind, device_id, operation, parameters, outcome) VALUES"
                   " ('t', 'request', 'N:hv', 'configure', ?, 'ok')", (json.dumps({"password": "Hunter2!"}),))
    assert operation_log.scrub(old) == 1
    assert b"Hunter2!" not in old.read_bytes()
    assert operation_log.scrub(old) == 0


def test_nestdaq_shows_redis_url_without_password_and_keeps_it(tmp_path, monkeypatch):
    import asyncio
    from devices.nestdaq import plugin
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))
    device = plugin.create_device()

    async def scenario():
        await device.op_configure({"registry_url": "redis://:s3cret@127.0.0.1:1/0"})
        shown = device.monitors()["nestdaq"]["registry_url"]
        assert shown == "redis://:***@127.0.0.1:1/0"
        await device.op_configure({"registry_url": shown, "step_timeout": 5})  # the screen sends it back
        assert device.registry_url == "redis://:s3cret@127.0.0.1:1/0"
        await device.drop_clients()
    asyncio.run(scenario())
