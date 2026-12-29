"""Taking older files over: the first form with one row per change, and files of the present form."""
import os
import sqlite3
import time
from contextlib import closing

import pytest

import history_import
import node
import units
from devices.readings import stored
from history_store import DAY, HistoryStore
from tests.histories import open_history
from tests.test_history_store import NOW, query, target  # noqa: F401
from trends import means
from value_history import ValueHistory

START = NOW * 1000 - 5 * 3_600_000


def older_file(path):
    """Recorded by a node that stopped once, first without and then with the times of the readings."""
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE value_series (series INTEGER PRIMARY KEY, device_id TEXT NOT NULL, item TEXT NOT NULL,
                UNIQUE (device_id, item));
            CREATE TABLE value_history (series INTEGER NOT NULL, at_ms INTEGER NOT NULL, value,
                PRIMARY KEY (series, at_ms)) WITHOUT ROWID;
            CREATE TABLE value_session (started_ms INTEGER PRIMARY KEY, until_ms INTEGER NOT NULL);
            CREATE TABLE read_period (device_id TEXT NOT NULL, read_group TEXT NOT NULL, from_ms INTEGER NOT NULL,
                until_ms INTEGER NOT NULL, interval_ms INTEGER, PRIMARY KEY (device_id, read_group, from_ms)) WITHOUT ROWID;
            CREATE VIEW value_log AS SELECT device_id, item, at_ms, value FROM value_history JOIN value_series USING (series);
            CREATE TABLE experiment (experiment_id TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER,
                PRIMARY KEY (experiment_id, from_ms));
            CREATE TABLE channel_map (logical_channel TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER,
                device_id TEXT NOT NULL, item TEXT NOT NULL, PRIMARY KEY (logical_channel, from_ms));
            INSERT INTO value_series VALUES (1, 'n:d', 'b/count'), (2, 'n:d', 'b/name');""")
        db.executemany("INSERT INTO value_history VALUES (?, ?, ?)", [(series, START + at, value) for series, at, value in (
            (1, 0, 5), (2, 0, "x"), (1, 60_000, 6), (1, 600_000, 7), (2, 600_000, "y"), (1, 660_000, None),
            (1, 700_000, 8))])
        db.executemany("INSERT INTO value_session VALUES (?, ?)", [
            (START, START + 300_000), (START + 600_000, START + 900_000)])
        db.executemany("INSERT INTO read_period VALUES ('n:d', ?, ?, ?, 1000)", [
            ("", START + 600_000, START + 900_000), ("b/count", START + 600_000, START + 800_000)])
        db.execute("INSERT INTO experiment VALUES ('E1', ?, NULL)", (START + 30_000,))
        db.execute("INSERT INTO channel_map VALUES ('beam', ?, NULL, 'n:d', 'b/count')", (START + 30_000,))


def finish(history):
    for _ in range(100):
        history.flush()
        if not history.importer.sources:
            return
    raise AssertionError(history.importer.status())


def seconds(past):
    return [(round(since - START / 1000, 3), round(until - START / 1000, 3), values) for since, until, values in past]


EXPECTED = [(0, 60, {"b/count": 5, "b/name": "x"}), (60, 300.001, {"b/count": 6, "b/name": "x"}),
            (600, 660, {"b/count": 7, "b/name": "y"}), (660, 700, {"b/name": "y"}),
            (700, 800.001, {"b/count": 8, "b/name": "y"}), (800.001, 900.001, {"b/name": "y"})]


def check(history, target):  # noqa: F811
    assert seconds(history.past("n:d", ["b"], START / 1000 - 10, START / 1000 + 2000)) == EXPECTED
    assert seconds(history.past("n:d", ["b/count"], START / 1000 + 100, START / 1000 + 610)) == [
        (100, 300.001, {"b/count": 6}), (600, 610, {"b/count": 7})]
    assert history.names.channels == {"beam": [((START + 30_000) / 1000, None, "n:d", "b/count")]}
    log = "SELECT part, at_ms, number FROM experiment_log WHERE experiment_id = 'E1' AND logical_channel = 'beam' ORDER BY 2"
    assert query(target, log)[:2] == [("", START + 30_000, 5), ("", START + 60_000, 6)]


def test_an_older_file(tmp_path, target):  # noqa: F811
    old = tmp_path / "old.sqlite3"
    older_file(old)
    before = old.read_bytes()
    history = ValueHistory(HistoryStore(target, tmp_path / "w"), str(old))
    # Its last minutes were written to both, there with a row for every reading.
    history.observe("n:d", {"b": {"count": 8, "name": "y"}}, now=START / 1000 + 750,
                    read_at={"": START + 750_000, "b/count": START + 750_000})
    finish(history)
    assert history.importer.status() == {"file": str(old), "done": 2, "total": 2, "error": ""}
    check(history, target)
    assert dict(query(target, "SELECT item, kind FROM series")) == {"b/count": "series", "b/name": "change"}
    # Once is enough, and the file has not been touched.
    history.close()
    old.rename(tmp_path / "away")
    again = ValueHistory(HistoryStore(target, tmp_path / "w"), str(old))
    finish(again)
    check(again, target)
    again.close()
    assert (tmp_path / "away").read_bytes() == before


def test_the_file_that_is_being_written(tmp_path):
    path = tmp_path / "h.sqlite3"
    older_file(path)
    history = open_history(path)
    finish(history)
    check(history, str(path))
    assert query(str(path), "SELECT count(*) FROM value_history") == [(7,)]
    # Later to another place, from both of its forms.
    history.observe("n:d", {"b": {"count": 9, "name": "y"}}, now=NOW, read_at={"": NOW * 1000})
    history.close()
    other = open_history(tmp_path / "other.sqlite3", str(path))
    finish(other)
    check(other, str(tmp_path / "other.sqlite3"))
    assert query(str(tmp_path / "other.sqlite3"), "SELECT number FROM value_log WHERE at_ms = %d AND item = 'b/count'"
                 % (NOW * 1000)) == [(9,)]


def test_goes_on_where_it_stopped(tmp_path, target, monkeypatch):  # noqa: F811
    monkeypatch.setattr(history_import, "ROWS", 2)
    monkeypatch.setattr(history_import, "PATIENCE", 0.001)
    older_file(tmp_path / "old.sqlite3")
    for _ in range(100):
        history = ValueHistory(HistoryStore(target, tmp_path / "w"), str(tmp_path / "old.sqlite3"))
        history.store.check()
        history.importer.work = history.importer.through(*history.importer.sources[-1])
        parts = sum(1 for _ in zip(range(2), history.importer.work))  # the node stops after two parts
        history.names.load()
        if parts < 2:
            break
        history.store.close()
    history.store.until = NOW * 1000
    check(history, target)
    history.store.close()


def test_samples_and_minutes_of_the_present_form(tmp_path, target):  # noqa: F811
    path, now = tmp_path / "source.sqlite3", int(time.time() * 1000) // 60_000 * 60_000
    HistoryStore(str(path), tmp_path / "w1").check()
    old = now - 40 * DAY
    recent = now - 10 * DAY
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO series VALUES (1, 'n:d', 'v', '', 'series', '')")
        db.executemany("INSERT INTO sample VALUES (1, ?, ?)", [(recent + 1000 * second, second) for second in range(60)])
        db.executemany("INSERT INTO sample_1m VALUES (1, ?, ?, ?, ?, 60)", [(old, 5, 1, 9), (recent, 29.5, 0, 59)])
    history = ValueHistory(HistoryStore(target, tmp_path / "w"), str(path))
    finish(history)
    history.store.tidied = 0
    history.flush()
    assert query(target, "SELECT at_ms, mean, low, high, reads FROM minute_log ORDER BY 1") == [
        (old, 5, 1, 9, 60), (recent, 29.5, 0, 59, 60)]
    assert query(target, "SELECT count(*) FROM sample_log") == [(60,)]
    if "://" in target:
        import psycopg
        with psycopg.connect(target, autocommit=True) as db:  # what stays when the samples are gone
            db.execute("ALTER MATERIALIZED VIEW sample_1m SET (timescaledb.materialized_only = true)")
        assert query(target, "SELECT reads FROM minute_log ORDER BY at_ms") == [(60,), (60,)]
    history.close()


def test_names_in_both_databases(tmp_path, target):  # noqa: F811
    history = ValueHistory(HistoryStore(target, tmp_path / "w"))
    for second in range(3):
        history.observe("n:d", {"b": {"count": second, "text": "a%d" % second}}, now=NOW + second, read_at={"": (NOW + second) * 1000})
    history.flush(now=NOW + 3)
    names = history.names
    from tests.test_channel_names import moment
    names.assign("all", "n:d", "b", moment(NOW + 1.5))
    names.add_experiment("E", moment(NOW + 1.5), moment(NOW + 10))
    assert query(target, "SELECT part, at_ms, number, text FROM experiment_log ORDER BY at_ms, part") == [
        ("text", NOW * 1000 + 1500, None, "a1"), ("count", NOW * 1000 + 2000, 2, None), ("text", NOW * 1000 + 2000, None, "a2")]
    assert names.items("n:d") == {"groups": ["b"], "items": ["b/count", "b/text"]}
    with pytest.raises(ValueError):
        names.assign("x", "n:d", "nothing")
    with pytest.raises(ValueError):
        names.change_periods("experiment", [("E", moment(NOW + 1.5), moment(NOW + 11), None),
                                            ("nobody", moment(1), moment(2), None)])
    assert names.listing()["experiments"][0]["valid_until"] == moment(NOW + 10).isoformat()
    assert [row[:2] for row in seconds(history.past("n:d", ["b/count"], NOW, NOW + 3))][0][0] == (NOW * 1000 - START) / 1000
    history.close()


def iseg(value, unit):
    return {"iseg": {"online": True, "modules": [{"line": "0", "address": "1", "channels": {
        "3": {"Status.currentMeasure": {"value": str(value), "unit": unit}}}}]}}


ISEG = "iseg/modules/0:1/channels/3/Status.currentMeasure"
SERIES = {ISEG + "/value": "series"}


def test_numbers_are_kept_in_units_without_a_prefix(tmp_path, target):  # noqa: F811
    history = ValueHistory(HistoryStore(target, tmp_path / "w"))
    for second, value in enumerate((iseg(900, "nA"), iseg(1.5, "uA"), iseg(1.5, "uA"), iseg(2, "odd"), iseg("x", "A"))):
        history.observe("n:d", value, now=NOW + second, read_at={"": (NOW + second) * 1000}, kinds=SERIES)
    mb = {"nestdaq": {"online": True, "services": [{"service": "a", "instances": [{"instance": "a-0", "mb_in": 2.5}]}]}}
    history.observe("n:q", mb, now=NOW, read_at={"": NOW * 1000})
    history.flush(now=NOW + 5)
    assert query(target, "SELECT value, unit FROM sample_log WHERE device_id = 'n:d' ORDER BY at_ms") == [
        (9e-7, "A"), (1.5e-6, "A"), (1.5e-6, "A"), (2, "odd")]
    assert query(target, "SELECT value, unit FROM sample_log WHERE device_id = 'n:q'") == [(2.5e6, "B/s")]
    past = history.past("n:d", [ISEG + "/value"], NOW, NOW + 5)
    assert [list(values.values()) for _, _, values in past] == [[9e-7], [1.5e-6], [2], ["x"]]
    assert means(history.past("n:q", ["nestdaq"], NOW, NOW + 5), stored("mb_in:a"))[0][1] == 2.5
    history.close()


def without_units(path):
    """As the file was before there were units."""
    with closing(sqlite3.connect(path)) as db:
        for name, in db.execute("SELECT name FROM sqlite_master WHERE type = 'view'").fetchall():
            db.execute(f"DROP VIEW {name}")
        db.executescript("""CREATE TABLE other (series INTEGER PRIMARY KEY, device_id TEXT NOT NULL, item TEXT NOT NULL,
                read_group TEXT NOT NULL, kind TEXT NOT NULL, UNIQUE (device_id, item));
            INSERT INTO other SELECT series, device_id, item, read_group, kind FROM series;
            DROP TABLE series; ALTER TABLE other RENAME TO series;""")


def test_files_without_units(tmp_path, target, monkeypatch):  # noqa: F811
    path, base = tmp_path / "source.sqlite3", NOW - 60 * 86400
    history = open_history(path)
    with monkeypatch.context() as patch:
        patch.setattr(units, "rule", lambda item: None)
        for start in (base, NOW):
            for second, value in enumerate((iseg(900, "nA"), iseg(800, "nA"), iseg(1.5, "uA"))):
                at = start + 60 * second
                history.observe("n:d", value, now=at, read_at={"": at * 1000}, kinds=SERIES)
        history.flush(now=NOW + 180)
        history.store.tidied = 0
        history.close()
    without_units(path)
    expected = [[9e-7], [8e-7], [1.5e-6]]
    # The file itself goes on, and its old rows are converted when they are read.
    history = open_history(path)
    history.flush(now=NOW + 180)
    assert [list(v.values()) for _, _, v in history.past("n:d", [ISEG + "/value"], NOW, NOW + 180)] == expected
    history.close()
    without_units(path)
    other = ValueHistory(HistoryStore(target, tmp_path / "w"), str(path))
    finish(other)
    other.store.until = (NOW + 180) * 1000
    assert [list(v.values()) for _, _, v in other.past("n:d", [ISEG + "/value"], NOW, NOW + 180)] == expected
    assert query(target, "SELECT DISTINCT unit FROM sample_log") == [("A",)]
    assert query(target, "SELECT mean, unit FROM minute_log WHERE at_ms < %d ORDER BY at_ms" % (NOW * 1000 - 40 * DAY)) == [
        (mean, "A") for mean, in expected]
    other.close()


def test_units():
    for unit, expected in {"nA": (-9, "A"), "kV": (3, "V"), "MB/s": (6, "B/s"), "m": (0, "m"), "mm": (-3, "m"), "℃": (0, "℃"),
                           "min": (0, "min"), "kg": (0, "kg"), "MeV": (6, "eV"), "Pa": (0, "Pa"), "hPa": (2, "Pa"),
                           "ppm": (0, "ppm"), "%": (0, "%"), "µA": (-6, "A"), "": (0, "")}.items():
        assert units.base(unit) == expected
    assert units.convert("values/items/x/previous/value", 3, "nC") == (3e-9, "C")
    assert units.beside("values/items/x/previous/value") == "values/items/x/unit"
    assert units.convert("rph034/channels/1/current", 12) == (1.2e-5, "A")
    assert units.from_base(1.5e-9, "nA") == pytest.approx(1.5)
    assert units.convert("something/else", 3) == (3, "")


def test_settings_with_two_places_become_one(tmp_path, monkeypatch):
    monkeypatch.setattr(node, "DB_PATH", tmp_path / "node.sqlite3")
    node.load_config()
    node.save_config({"monitor_db": "old.sqlite3", "history_store": "postgresql:///metis"})
    for _ in range(2):
        config = node.load_config()
        assert (config["monitor_db"], config["history_import"]) == ("postgresql:///metis", "old.sqlite3")


def test_files_that_are_no_history(tmp_path):
    (tmp_path / "text").write_text("no database, only text")
    sqlite3.connect(tmp_path / "empty").close()
    for name in ("text", "empty", "missing", "a\x00b"):
        with pytest.raises(ValueError):
            history_import.check_file(str(tmp_path / name))
    assert not os.path.exists(tmp_path / "missing")
