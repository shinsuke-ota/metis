"""Names of channels and periods of experiments, kept apart and brought together in the views."""
import asyncio
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import pytest

import operation_log
from channel_names import KEEP, from_assignments
from devices.experiment_map.plugin import create_device
from tests.histories import open_history


def moment(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc)


def rows(path, sql):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(sql).fetchall()


@pytest.fixture
def history(tmp_path):
    history = open_history(tmp_path / "h.sqlite3")
    history.path = tmp_path / "h.sqlite3"
    for at in range(10, 100, 10):
        history.observe("n:a", {"x": at, "y": -at}, now=at)
    history.flush(now=100)
    return history


def reopened(path):
    history = open_history(path)
    history.flush()
    return history


def experiments(history):
    return [tuple(row) for row in rows(history.path, "SELECT experiment_id, from_ms / 1000, until_ms / 1000 "
                                                     "FROM experiment ORDER BY from_ms, experiment_id")]


def test_an_experiment_changes_and_the_cabling_stays(history):
    names = history.names
    names.assign("beam", "n:a", "x", moment(20))
    names.add_experiment("E1", moment(35))
    names.add_experiment("E2", moment(65))
    assert experiments(history) == [("E1", 35, 65), ("E2", 65, None)]
    log = "SELECT at_ms / 1000, number FROM experiment_log WHERE logical_channel = 'beam' AND experiment_id = '{}' ORDER BY 1"
    # The value a channel already had is shown at the moment the experiment began.
    assert rows(history.path, log.format("E1")) == [(35, 30), (40, 40), (50, 50), (60, 60)]
    assert rows(history.path, log.format("E2")) == [(65, 60), (70, 70), (80, 80), (90, 90)]
    # The channel moves to another item in the middle of an experiment.
    names.assign("beam", "n:a", "y", moment(75))
    assert rows(history.path, log.format("E2")) == [(65, 60), (70, 70), (75, -70), (80, -80), (90, -90)]
    assert len(rows(history.path, "SELECT * FROM channel_log")) == 9


def test_periods_of_experiments(history):
    names = history.names
    names.add_experiment("A", moment(10))
    names.add_experiment("B", moment(50))
    with pytest.raises(ValueError):
        names.add_experiment("B", moment(60))
    names.change_periods("experiment", [("B", moment(50), moment(40), KEEP)])
    assert experiments(history) == [("A", 10, 40), ("B", 40, None)]
    names.add_experiment("between", moment(20), moment(30), alone=False)  # beside A
    names.add_experiment("early", moment(5))  # ends where the next one begins
    assert experiments(history) == [("early", 5, 10), ("A", 10, 40), ("between", 20, 30), ("B", 40, None)]
    names.change_periods("experiment", [("B", moment(40), KEEP, moment(80))])
    names.add_experiment("B", moment(90), alone=False)  # a second beam time
    names.change_periods("experiment", [("A", moment(10), KEEP, None)])
    before = experiments(history)
    assert before == [("early", 5, 10), ("A", 10, None), ("between", 20, 30), ("B", 40, 80), ("B", 90, None)]
    for change in (("B", moment(90), moment(70), KEEP), ("B", moment(40), KEEP, moment(95)),
                   ("A", moment(10), moment(3), KEEP), ("A", moment(11), moment(12), KEEP)):
        with pytest.raises(ValueError):
            names.change_periods("experiment", [change])
    assert experiments(history) == before


def test_changing_many_channels_together(history):
    names = history.names
    for name, item in (("a", "x"), ("b", "y"), ("c", "x")):
        names.assign(name, "n:a", item, moment(50))
    names.assign("c", "n:a", "y", moment(70))
    with pytest.raises(ValueError):
        names.assign("c", "n:a", "y", moment(80))
    names.change_periods("channel_map", [(name, moment(start), moment(20), KEEP)
                                         for name, start in (("a", 50), ("b", 50), ("c", 50))])
    assert names.channels == {"a": [(20, None, "n:a", "x")], "b": [(20, None, "n:a", "y")],
                              "c": [(20, 70, "n:a", "x"), (70, None, "n:a", "y")]}
    names.change_periods("channel_map", [("c", moment(70), moment(60), KEEP)])
    assert names.channels["c"] == [(20, 60, "n:a", "x"), (60, None, "n:a", "y")]
    before = dict(names.channels)
    with pytest.raises(ValueError):  # one that cannot change keeps all as they are
        names.change_periods("channel_map", [("a", moment(20), moment(30), KEEP), ("c", moment(60), moment(20), KEEP)])
    assert names.channels == before == reopened(history.path).names.channels


def test_removing(history):
    names = history.names
    x, y = ("n:a", "x"), ("n:a", "y")

    def remove(table, *periods):
        names.change_periods(table, [(name, moment(start), KEEP, KEEP) for name, start in periods], remove=True)
    names.assign("a", *x, moment(20))
    names.assign("b", *x, moment(50))
    names.assign("a", *y, moment(50))  # by mistake
    remove("channel_map", ("a", 50))
    assert names.channels == {"a": [(20, None, *x)], "b": [(50, None, *x)]}
    names.assign("a", *y, moment(50))
    names.assign("a", *x, moment(70))
    remove("channel_map", ("a", 50))  # one that has ended leaves a gap
    assert names.channels["a"] == [(20, 50, *x), (70, None, *x)]
    names.assign("a", *y, moment(80))
    names.assign("a", *x, moment(90))
    with pytest.raises(ValueError):  # all or none
        remove("channel_map", ("a", 90), ("a", 91))
    remove("channel_map", ("a", 80), ("a", 90))
    assert names.channels["a"] == [(20, 50, *x), (70, None, *x)]
    remove("channel_map", ("a", 20), ("a", 70), ("b", 50))
    assert names.channels == {} and rows(history.path, "SELECT * FROM channel_log") == []
    names.assign("a", *x, moment(20))  # the values are still there
    assert len(rows(history.path, "SELECT * FROM channel_log")) == 8
    names.add_experiment("E1", moment(10))
    names.add_experiment("E2", moment(50))
    remove("experiment", ("E2", 50))
    assert experiments(history) == [("E1", 10, None)]


def test_assignments_by_experiment_are_taken_over(tmp_path):
    path = tmp_path / "h.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""CREATE TABLE channel_assignment (experiment_id TEXT, logical_channel TEXT, device_id TEXT,
                item TEXT, from_ms INTEGER, until_ms INTEGER);
            CREATE VIEW channel_log AS SELECT * FROM channel_assignment;
            INSERT INTO channel_assignment VALUES ('Akeno', 'PMT-0', 'n:a', 'x', 50000, NULL);""")
    names = reopened(path).names
    assert names.channels == {"PMT-0": [(50, None, "n:a", "x")]}
    assert names.listing()["experiments"] == [
        {"experiment_id": "Akeno", "valid_from": "1970-01-01T00:00:50+00:00", "valid_until": None}]
    names.change_periods("channel_map", [("PMT-0", moment(50), moment(20), KEEP)])
    assert reopened(path).names.channels == {"PMT-0": [(20, None, "n:a", "x")]}  # only once
    assert from_assignments([("E1", "a", "d", "x", 1, 5), ("E2", "a", "d", "x", 5, None),  # copied for each experiment
                             ("E1", "b", "d", "x", 1, None), ("E2", "b", "d", "y", 5, None)]) == (
        [("E1", 1, None), ("E2", 5, None)],
        [("a", 1, None, "d", "x"), ("b (E1)", 1, None, "d", "x"), ("b (E2)", 5, None, "d", "y")])


def test_operations(history, tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))
    device = create_device()
    device.bind_value_history(lambda: history)

    def operate(name, **parameters):
        return asyncio.run(device.operate(name, parameters))
    assert operate("add_experiment", experiment_id="E1", valid_from="2026-01-01T00:00:00+09:00")["experiments"] == [
        {"experiment_id": "E1", "valid_from": "2025-12-31T15:00:00+00:00", "valid_until": None}]
    first = {"experiment_id": "E1", "valid_from": "2025-12-31T15:00:00+00:00"}
    ended = operate("change_experiment", periods=[first], new_valid_until="2026-01-05T00:00:00+09:00")
    assert ended["experiments"][0]["valid_until"] == "2026-01-04T15:00:00+00:00"
    assert operate("change_experiment", periods=[first])["experiments"] == ended["experiments"]
    assert operate("change_experiment", periods=[first], new_valid_until=None)["experiments"][0]["valid_until"] is None
    assert operate("assign", logical_channel="a", device_id="n:a", item="x")["channels"][0]["item"] == "x"
    listed = operate("list")
    assert operate("delete_experiment", periods=listed["experiments"])["experiments"] == []
    assert operate("delete_channels", periods=[
        {"logical_channel": "a", "valid_from": listed["channels"][0]["valid_from"]}])["channels"] == []
    assert [entry["parameters"]["deleted"] for entry in operation_log.query()] == [
        listed["channels"], listed["experiments"]]  # in full, though not all of it was sent
    operate("add_experiment", experiment_id="E1", valid_from="2026-01-01T00:00:00+09:00")
    for name, wrong in (("assign", {"logical_channel": "b", "device_id": "n:a", "item": "z"}),
                        ("change_channels", {"periods": []}), ("delete_channels", {}),
                        ("change_experiment", {"periods": [first], "new_valid_from": None}),
                        ("add_experiment", {"experiment_id": "E3", "valid_from": "2026-02-01T00:00:00"}), ("nothing", {})):
        with pytest.raises(ValueError):
            operate(name, **wrong)
