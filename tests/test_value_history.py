"""The history of every monitor value: taking values apart, writing changes, and a real tree of nodes."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import pytest

import value_history
from tests.fake_devices import FakeAmaneq
from tests.test_tree import http, nodes, wait_for  # noqa: F401
from value_history import ValueHistory, flatten


def rows(path, sql="SELECT device_id, item, at_ms, value FROM value_log ORDER BY at_ms, item", *parameters):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(sql, parameters).fetchall()


def test_every_kind_of_value_gets_an_item():
    assert flatten({"dev": {
        "on": True, "nothing": None, "nan": float("nan"), "text": "設定", "big": 2**70, "empty": [], "mask": [3, 5],
        "channels": [{"channel": 32, "rate": 1.5}, {"channel": 33, "rate": 2.5}],
        "modules": [{"line": "0", "address": "1", "a/b%": 1}, {"line": "0", "address": "2"}],
        "links": [{"from": "a"}, {"from": "b"}], "same": [{"name": "x"}, {"name": "x"}]}}) == {
        "dev/on": 1, "dev/nothing": None, "dev/nan": None, "dev/text": "設定", "dev/big": str(2**70),
        "dev/empty": "[]", "dev/mask": "[3, 5]",
        "dev/channels/32/channel": 32, "dev/channels/32/rate": 1.5,
        "dev/channels/33/channel": 33, "dev/channels/33/rate": 2.5,
        "dev/modules/0:1/line": "0", "dev/modules/0:1/address": "1", "dev/modules/0:1/a%2Fb%25": 1,
        "dev/modules/0:2/line": "0", "dev/modules/0:2/address": "2",
        "dev/links": '[{"from": "a"}, {"from": "b"}]', "dev/same": '[{"name": "x"}, {"name": "x"}]'}


def test_changes_disappearance_and_sessions(tmp_path):
    path = tmp_path / "h.sqlite3"
    history = ValueHistory(path)
    history.observe("n:d", {"a": 1, "b": "x", "password": "geheim", "url": "redis://:geheim@host"}, now=1)
    history.observe("n:d", {"a": 1, "b": "x", "password": "geheim", "url": "redis://:geheim@host"}, now=2)
    history.observe("n:d", {"a": 2, "b": "x"}, now=3)
    history.flush(now=4)
    history.observe_catalog({"n:d": {"connected": False, "monitors": {"a": 2}}}, now=5)
    history.observe_catalog({"n:d": {"connected": True, "monitors": {"a": 2}, "state": "healthy"}}, now=6)
    history.flush(now=7)
    assert rows(path) == [
        ("n:d", "a", 1000, 1), ("n:d", "b", 1000, "x"), ("n:d", "password", 1000, "***"),
        ("n:d", "url", 1000, "redis://:***@host"),
        ("n:d", "a", 3000, 2), ("n:d", "password", 3000, None), ("n:d", "url", 3000, None),
        ("n:d", "a", 5000, None), ("n:d", "b", 5000, None),
        ("n:d", "a", 6000, 2), ("n:d", "state", 6000, "healthy")]
    # A restarted node writes everything again, in a session of its own.
    again = ValueHistory(path)
    again.observe("n:d", {"a": 2}, now=100)
    again.flush(now=101)
    assert rows(path)[-1] == ("n:d", "a", 100000, 2)
    assert rows(path, "SELECT * FROM value_session") == [(1000, 7000), (100000, 101000)]


def test_values_changed_in_place_before_the_flush(tmp_path):
    path = tmp_path / "h.sqlite3"
    history, values = ValueHistory(path), {"hooks": {"pre_start": "old"}, "list": [{"name": "x", "v": 1}]}
    history.observe("n:d", values, now=1)
    values["hooks"]["pre_start"], values["list"][0]["v"] = "new", 2
    history.observe("n:d", values, now=2)
    history.flush(now=3)
    assert [row[1:] for row in rows(path) if row[1] != "list/x/name"] == [
        ("hooks/pre_start", 1000, "old"), ("list/x/v", 1000, 1), ("hooks/pre_start", 2000, "new"), ("list/x/v", 2000, 2)]


def test_a_channel_keeps_its_name_when_the_module_is_replaced(tmp_path):
    path = tmp_path / "h.sqlite3"
    history = ValueHistory(path)

    def moment(seconds):
        return datetime.fromtimestamp(seconds, timezone.utc)

    def channels(first, second):
        return {"hv": {"channels": [{"channel": 1, "v": first}, {"channel": 10, "v": second}]}}
    history.observe("n:hv", channels(100, 900), now=1)
    history.observe("n:hv", channels(110, 910), now=5)
    history.observe("n:hv", channels(120, 920), now=9)
    history.flush(now=10)
    with pytest.raises(ValueError):
        history.names.assign("dc1", "n:hv", "hv/channels/2", moment(3))
    history.names.assign("dc1", "n:hv", "hv/channels/1", moment(3))  # a group: must not include channel 10
    with pytest.raises(ValueError):
        history.names.assign("dc1", "n:hv", "hv/channels/10/v", moment(3))
    history.names.assign("dc1", "n:hv", "hv/channels/10/v", moment(7))
    assert rows(path, "SELECT part, at_ms, value FROM channel_log WHERE part != 'channel' ORDER BY at_ms") == [
        ("v", 3000, 100), ("v", 5000, 110), ("", 7000, 910), ("", 9000, 920)]
    assert [(entry["item"], entry["valid_until"]) for entry in history.names.listing()["channels"]] == [
        ("hv/channels/1", "1970-01-01T00:00:07+00:00"), ("hv/channels/10/v", None)]
    assert history.names.items("n:hv")["groups"] == ["hv", "hv/channels", "hv/channels/1", "hv/channels/10"]


def test_unwritable_file_keeps_values_then_starts_over(tmp_path, monkeypatch):
    path = tmp_path / "h.sqlite3"
    history = ValueHistory(path)
    write, broken = history.write, [True]

    def failing(until):
        if broken[0]:
            raise sqlite3.OperationalError("disk full")
        write(until)
    monkeypatch.setattr(history, "write", failing)
    history.observe("n:d", {"a": 1}, now=1)
    history.flush(now=1)
    broken[0] = False
    history.flush(now=2)
    assert rows(path) == [("n:d", "a", 1000, 1)]
    broken[0] = True
    monkeypatch.setattr(value_history, "MAX_WAITING", 0)
    history.observe("n:d", {"a": 2}, now=3)
    history.flush(now=3)
    broken[0] = False
    history.observe_catalog({"n:d": {"connected": True, "monitors": {"a": 2}, "state": "healthy"}}, now=9)
    history.flush(now=9)
    assert rows(path, "SELECT * FROM value_session") == [(1000, 2000), (9000, 9000)]
    assert ("n:d", "a", 9000, 2) in rows(path)


def test_parent_records_amaneq_and_rph034_of_its_children(nodes, tmp_path):  # noqa: F811
    path = tmp_path / "monitor.sqlite3"
    board = FakeAmaneq("127.0.0.31")
    try:
        parent = nodes("P", node_id="P", monitor_db=str(path), monitor_mode="both",
                       management_plugins={"map": "experiment_map"})
        assert http("GET", parent.url + "/api/config")[1]["monitor_mode"] == "change"
        nodes("H", node_id="H", parent_ws=parent.ws, device_plugin="rph034")
        child = nodes("C", node_id="C", parent_ws=parent.ws, device_plugin="amaneq")
        wait_for(lambda: "C:amaneq" in parent.devices())
        status, body = http("POST", parent.url + "/api/devices/C:amaneq/operations",
                            {"operation": "configure", "parameters": {"host": "127.0.0.31", "mezzanine": "up"}})
        assert status == 200, body

        def latest(device_id, item):
            found = rows(path, "SELECT value FROM value_log WHERE device_id=? AND item=? ORDER BY at_ms DESC", device_id, item)
            return found[0][0] if found else "never"
        wait_for(lambda: latest("C:amaneq", "amaneq/channels/31/count") not in ("never", None), 25)
        assert latest("C:amaneq", "amaneq/host") == "127.0.0.31"
        assert latest("H:rph034", "rph034/channels/4/label") == ""
        assert latest("H:rph034", "state") == "unknown"
        status, body = http("POST", parent.url + "/api/devices/P:map/operations", {"operation": "assign", "parameters": {
            "logical_channel": "beam", "device_id": "C:amaneq", "item": "amaneq/channels/31",
            "valid_from": "2026-01-01T00:00:00+09:00"}})
        assert status == 200, body
        assert {part for part, in rows(path, "SELECT DISTINCT part FROM channel_log")} >= {"count", "channel"}
        # The board's values have the times of its own readings; the unconnected supply was never read.
        groups = dict(rows(path, """SELECT read_group, max(until_ms - from_ms) FROM read_period
                                    WHERE device_id = 'C:amaneq' GROUP BY read_group"""))
        assert {"", "amaneq/channels", "amaneq/scaler_frames", "amaneq/hbf_state", "amaneq/xadc"} == groups.keys()
        assert groups["amaneq/channels"] >= 1000
        assert rows(path, "SELECT DISTINCT read_group FROM read_period WHERE device_id = 'H:rph034'") == [("",)]
        child.stop()
        wait_for(lambda: latest("C:amaneq", "amaneq/channels/31/count") is None, 25)
        # An operator can turn recording off again.
        parent.configure(node_id="P", monitor_db="")
    finally:
        board.close()
