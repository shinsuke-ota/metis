"""The tables of the history store, in SQLite and, if METIS_TEST_POSTGRES names a server, in TimescaleDB.

METIS_TEST_POSTGRES=postgresql://postgres@127.0.0.1/postgres python -m pytest tests/test_history_store.py
Each test makes a database of its own there and removes it.
"""
import os
import sqlite3
import time
import uuid
from contextlib import closing

import pytest

import history_store
from devices.amaneq.plugin import AmaneqDevice
from history_store import Batch, HistoryStore, check_target
from tests.fake_devices import FakeAmaneq
from tests.test_tree import http, nodes, wait_for  # noqa: F401
from value_history import ValueHistory, kind_of

SERVER = os.getenv("METIS_TEST_POSTGRES", "")
NOW = int(time.time()) // 60 * 60 - 600  # a full minute, ten minutes ago


@pytest.fixture(params=["sqlite", "postgres"])
def target(request, tmp_path):
    if request.param == "sqlite":
        yield str(tmp_path / "store.sqlite3")
        return
    if not SERVER:
        pytest.skip("METIS_TEST_POSTGRES is not set")
    import psycopg
    name = "metis_test_" + uuid.uuid4().hex[:12]
    with psycopg.connect(SERVER, autocommit=True) as db:
        db.execute(f"CREATE DATABASE {name}")
        yield SERVER.rsplit("/", 1)[0] + "/" + name
        db.execute(f"DROP DATABASE {name} WITH (FORCE)")


def query(target, sql):
    if "://" in target:
        import psycopg
        with psycopg.connect(target) as db:
            return db.execute(sql).fetchall()
    with closing(sqlite3.connect(target)) as db:
        return db.execute(sql).fetchall()


SAMPLES = "SELECT item, at_ms, value FROM sample_log ORDER BY at_ms, item"
CHANGES = "SELECT item, at_ms, number, text FROM change_log ORDER BY at_ms, item"


def board(count, online=True, name="x"):
    return {"b": {"online": online, "name": name, "limit": 5, "count": count, "secret": "s"}}


KINDS = {"b": "change", "b/count": "series", "b/secret": "off"}


@pytest.fixture
def history(tmp_path, target):
    store = HistoryStore(target, tmp_path / "waiting.sqlite3")
    history = ValueHistory(tmp_path / "old.sqlite3", store)
    yield history
    store.close()


def see(history, second, values, read=None):
    read_at = {"": (NOW + second) * 1000, "b/count": (NOW + (second if read is None else read)) * 1000}
    history.observe("n:d", values, now=NOW + second, read_at=read_at, kinds=KINDS)


def ms(second):
    return (NOW + second) * 1000


def test_kinds():
    kinds = {"a": "change", "a/*/v": "series", "a/3": "off", "a/x/v": "change"}
    assert [kind_of(item, kinds) for item in ("a/1/v", "a/1/w", "a/3/v", "a/x/v", "ab", "a")] == [
        "series", "change", "off", "change", None, "change"]


def test_numbers_at_every_reading_and_the_rest_when_it_changes(history, target):
    for second in range(5):
        see(history, second, board(7 if second < 3 else 8, online=second < 4))
    see(history, 5, board(8, online=False), read=4)  # not read again
    history.flush(now=NOW + 6)
    history.store.flush()
    assert query(target, SAMPLES) == [("b/count", ms(second), 7 if second < 3 else 8) for second in range(5)]
    assert query(target, CHANGES) == [("b/limit", ms(0), 5, None), ("b/name", ms(0), None, "x"),
                                      ("b/online", ms(0), 1, None), ("b/online", ms(4), 0, None)]
    assert query(target, "SELECT read_group, from_ms, until_ms, interval_ms FROM read_period ORDER BY 1") == [
        ("", ms(0), ms(5), 1000), ("b/count", ms(0), ms(4), 1000)]
    assert dict(query(target, "SELECT item, kind FROM series")) == {
        "b/count": "series", "b/limit": "change", "b/name": "change", "b/online": "change"}
    history.observe("n:d", None, now=NOW + 7)
    history.flush(now=NOW + 7)
    history.store.flush()
    gone = query(target, CHANGES)[4:]
    assert {row[0] for row in gone} == {"b/limit", "b/name", "b/online"} and all(row[2:] == (None, None) for row in gone)
    assert len(query(target, SAMPLES)) == 5


def test_defaults_without_kinds(history, target):
    for second in range(2):
        history.observe("n:d", {"v": 1, "on": True, "text": "12", "gone": None}, now=NOW + second, read_at={"": ms(second)})
    history.flush(now=NOW + 2)
    history.store.flush()
    assert query(target, SAMPLES) == [("v", ms(0), 1), ("v", ms(1), 1)]
    assert query(target, CHANGES) == [("on", ms(0), 1, None), ("text", ms(0), None, "12")]


def test_numbers_sent_as_text_and_a_change_of_kinds(history, target):
    def seen(second, kinds):
        history.observe("n:d", {"a": "1.5", "b": 2}, now=NOW + second, read_at={"": ms(second)}, kinds=kinds)
    seen(0, {"a": "series"})
    seen(1, {"a": "series", "b": "change"})
    seen(2, {"a": "off", "b": "change"})
    seen(3, {"a": "off", "b": "change"})
    history.flush(now=NOW + 4)
    history.store.flush()
    assert query(target, SAMPLES) == [("a", ms(0), 1.5), ("b", ms(0), 2), ("a", ms(1), 1.5)]
    assert ("b", ms(1), 2, None) in query(target, CHANGES)
    # The old tables show that the item was left out from then on.
    assert query(str(history.path), "SELECT at_ms, value FROM value_log WHERE item = 'a' ORDER BY 1")[-1] == (ms(2), None)


def test_minutes(history, target):
    for second in range(150):
        see(history, second, board(second))
    history.flush(now=NOW + 150)
    history.store.flush()
    if "://" in target:
        import psycopg
        with psycopg.connect(target, autocommit=True) as db:
            db.execute("CALL refresh_continuous_aggregate('sample_1m', NULL, NULL)")
    expected = [("b/count", ms(0), 29.5, 0, 59, 60), ("b/count", ms(60), 89.5, 60, 119, 60),
                ("b/count", ms(120), 134.5, 120, 149, 30)]
    sql = "SELECT item, at_ms, mean, low, high, reads FROM minute_log ORDER BY at_ms"
    assert query(target, sql) == expected
    see(history, 1000, board(0))
    late = Batch()
    late.series["n:d", "b/count"] = "b/count", "series"
    late.samples["n:d", "b/count", ms(61) + 500] = 1000.0
    history.store.add(late)
    history.store.tidied = 0
    history.store.flush()
    if "://" not in target:
        assert query(target, sql)[1] == ("b/count", ms(60), (89.5 * 60 + 1000) / 61, 60, 1000, 61)


def test_minutes_of_samples_that_waited_for_days(target, tmp_path):
    if "://" not in target:
        pytest.skip("SQLite sums up every minute that is written")
    import psycopg
    store = HistoryStore(target, tmp_path / "w")
    old = NOW * 1000 - 10 * history_store.DAY
    for part in range(2):  # the second batch belongs to the same minute
        batch = Batch()
        batch.series["d", "v"] = "", "series"
        batch.samples = {("d", "v", old + 1000 * (part * 30 + second)): float(second) for second in range(30)}
        store.add(batch)
    store.flush()
    assert store.status()["error"] == ""
    store.close()
    with psycopg.connect(target, autocommit=True) as db:  # what stays when the samples are gone
        db.execute("ALTER MATERIALIZED VIEW sample_1m SET (timescaledb.materialized_only = true)")
        assert db.execute("SELECT at_ms, mean, reads FROM sample_1m").fetchall() == [(old, 14.5, 60)]


def test_waiting_values_stay_with_their_destination(tmp_path, monkeypatch):
    import node
    monkeypatch.setattr(node, "DB_PATH", tmp_path / "node.sqlite3")
    one, other = (node.open_history(str(tmp_path / "old"), str(tmp_path / name)).store for name in "ab")
    batch = Batch()
    batch.periods["d", "", 1] = 2, None
    one.waiting.add([batch])
    assert len(one.waiting) == 1 and len(other.waiting) == 0


def test_old_samples_go_and_minutes_stay_in_sqlite(tmp_path):
    path = str(tmp_path / "s.sqlite3")
    store, batch, old = HistoryStore(path, tmp_path / "w"), Batch(), int(time.time() * 1000) - 32 * history_store.DAY
    batch.series["d", "v"] = "", "series"
    batch.samples = {("d", "v", old): 1.0, ("d", "v", old + 32 * history_store.DAY): 2.0}
    store.database.open()
    store.database.write(batch)
    store.close()  # the minutes are summed up when it is opened again
    store = HistoryStore(path, tmp_path / "w")
    store.check()
    store.flush()
    assert [row[2] for row in query(path, SAMPLES)] == [2]
    assert query(path, "SELECT mean FROM sample_1m ORDER BY at_ms") == [(1,), (2,)]
    store.close()


def test_nothing_is_lost_while_the_database_is_away(history, target, tmp_path, monkeypatch):
    database, away = history.store.database, [True]
    open_database = database.open

    def opening():
        if away[0]:
            raise database.errors[0]("not there")
        open_database()
    monkeypatch.setattr(database, "open", opening)
    for second in range(12):
        see(history, second, board(second))
        history.flush(now=NOW + second)
        history.store.flush()
    assert history.store.status()["waiting"] == 12 and "not there" in history.store.status()["error"]
    # The node restarts, and the values that waited are written first.
    again = HistoryStore(target, tmp_path / "waiting.sqlite3")
    assert again.status()["waiting"] == 12
    batch = Batch()
    batch.series["n:d", "b/count"] = "b/count", "series"
    batch.samples["n:d", "b/count", ms(12)] = 12.0
    again.add(batch)
    again.flush()
    assert again.status()["waiting"] == 0 and again.status()["error"] == ""
    assert query(target, SAMPLES) == [("b/count", ms(second), second) for second in range(13)]
    assert query(target, "SELECT until_ms - from_ms FROM read_period") == [(11000,), (11000,)]
    again.close()
    away[0] = False
    history.store.left = 0


def test_text_postgres_cannot_take(history, target):
    see(history, 0, board(1, name="a\x00b\ud800"))
    history.flush(now=NOW + 1)
    history.store.flush()
    assert history.store.status()["error"] == ""
    assert len(query(target, CHANGES)) == 3


def test_a_full_waiting_file_drops_the_oldest(tmp_path, monkeypatch):
    monkeypatch.setattr(history_store, "WAITING_MAX", 40_000)
    waiting = history_store.Waiting(tmp_path / "w.sqlite3")
    for number in range(60):
        batch = Batch()
        batch.changes = {("d", "v", number): os.urandom(1000).hex()}
        waiting.add([batch])
    assert 0 < waiting.dropped < 60 and len(waiting) == 60 - waiting.dropped
    assert next(iter(waiting.first()[1].changes))[2] == waiting.dropped


def test_targets():
    for good in ("postgresql:///metis", "postgresql://metis@db/metis", "history.sqlite3"):
        check_target(good)
    for bad in ("postgresql://metis:pw@db/metis", "postgresql:///metis?password=pw", "mysql://db/x"):
        with pytest.raises(ValueError):
            check_target(bad)


def test_unsaved_channels_of_amaneq():
    import asyncio
    device = AmaneqDevice()
    assert "off" not in device.history_kinds().values()
    asyncio.run(device.operate("set_unsaved_channels", {"channels": [40, 3]}))
    assert device.settings()["unsaved_channels"] == [3, 40] == device.monitors()["amaneq"]["unsaved_channels"]
    kinds = device.history_kinds()
    assert kind_of("amaneq/channels/3/rate", kinds) == "off" and kind_of("amaneq/channels/4/rate", kinds) == "series"
    assert kind_of("amaneq/channels/4/channel", kinds) == "change"
    asyncio.run(device.operate("configure", {"host": "", "mezzanine": "up"}))
    assert device.settings()["unsaved_channels"] == [3, 40]
    for bad in ([128], ["1"], [True], None):
        with pytest.raises(ValueError):
            asyncio.run(device.operate("set_unsaved_channels", {"channels": bad}))


def test_a_board_of_a_child_node(nodes, tmp_path, target):  # noqa: F811
    host = "127.0.0.33" if "://" in target else "127.0.0.32"
    board = FakeAmaneq(host)
    try:
        parent = nodes("P", node_id="P", monitor_db=str(tmp_path / "old.sqlite3"), history_store=target)
        assert http("PUT", parent.url + "/api/config", {
            "node_id": "P", "history_store": str(tmp_path / "old.sqlite3")})[0] == 422
        assert http("PUT", parent.url + "/api/config", {
            "node_id": "P", "history_store": "postgresql://u:pw@127.0.0.1/x"})[0] == 422
        nodes("C", node_id="C", parent_ws=parent.ws, device_plugin="amaneq")
        wait_for(lambda: "C:amaneq" in parent.devices())

        def operate(operation, parameters):
            status, body = http("POST", parent.url + "/api/devices/C:amaneq/operations",
                                {"operation": operation, "parameters": parameters})
            assert status == 200, body
        operate("set_unsaved_channels", {"channels": [5]})
        operate("configure", {"host": host, "mezzanine": "up"})
        counts = "SELECT item, count(*) FROM sample_log WHERE item LIKE 'amaneq/channels/%/count' GROUP BY 1"

        def written():
            found = dict(query(target, counts))
            return found if found and min(found.values()) >= 4 else None
        found = wait_for(written, 30)
        assert len(found) == 31 and "amaneq/channels/5/count" not in found
        assert not query(target, "SELECT 1 FROM series WHERE item LIKE 'amaneq/channels/5/%'")
        assert ("amaneq/unsaved_channels", "[5]") in query(target, "SELECT item, text FROM change_log")
        assert http("GET", parent.url + "/api/states")[1]["history_store"]["error"] == ""
    finally:
        board.close()
