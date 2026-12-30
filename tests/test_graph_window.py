"""Graphs of a chosen time, read from the monitor history itself."""
import sqlite3
import time

import pytest

from history_store import HistoryStore
from tests.histories import open_history
from tests.test_calculated_values import board
from tests.test_history_store import target  # noqa: F401
from tests.test_tree import http, nodes, wait_for  # noqa: F401
from trends import Trends
from value_history import ValueHistory

NOW = int(time.time()) // 3600 * 3600 - 7200


def seen(history, seconds, value=lambda second: 10.0, device="n:a"):
    """The device is read at each of these seconds after NOW, and the node looks every second."""
    for second in seconds:
        history.observe_catalog({device: {**board({3: value(second)}), "read_at": {"": (NOW + second) * 1000}}},
                                now=NOW + second)


def drawn(tmp_path, history, start, end, series=((None, None, "n:a/rate:3"),)):
    return Trends(tmp_path / "t.sqlite3").window(history, series, NOW + start, NOW + end, time.time())


def gaps(points):
    return [(round(points[i - 1][0] - NOW), round(points[i + 1][0] - NOW)) for i, p in enumerate(points) if p is None]


@pytest.fixture
def history(tmp_path, target):  # noqa: F811
    history = ValueHistory(HistoryStore(target, tmp_path / "waiting.sqlite3"))
    yield history
    history.store.close()


def test_short_gaps_are_seen_in_an_hour(tmp_path, history):
    # Twenty seconds end a period of reading, five do not, and two are only a late reading.
    missing = {*range(1000, 1020), *range(2000, 2005), 3000}
    seen(history, [s for s in range(3600) if s not in missing], lambda s: 90.0 if s == 500 else 10.0)
    history.flush(now=NOW + 3600)
    points = drawn(tmp_path, history, 0, 3600)
    assert gaps(points) == [(999, 1020), (2000, 2005)]
    assert points[0][0] == NOW and points[-1][0] == pytest.approx(NOW + 3600, abs=1)
    assert max(p[3] for p in points if p) == 90 and len(points) > 700
    # A closer look, and one that begins and ends within a gap.
    assert gaps(drawn(tmp_path, history, 990, 1030)) == [(999, 1020)]
    assert drawn(tmp_path, history, 1003, 1017) == []
    # So short that it has too few readings of its own to tell how often there should be one.
    assert drawn(tmp_path, history, 2001, 2005) == []
    assert drawn(tmp_path, history, 1998, 2003)[-1][0] == pytest.approx(NOW + 2000, abs=0.1)
    assert gaps(drawn(tmp_path, history, 1998, 2007)) == [(2000, 2005)]
    assert drawn(tmp_path, history, -500, -100) == []


def test_rare_readings_are_not_gaps(tmp_path, history):
    seen(history, range(0, 3600, 60))
    history.flush(now=NOW + 3600)
    assert gaps(drawn(tmp_path, history, 0, 3600)) == []


def test_long_times_are_drawn_from_the_minutes(tmp_path, history):
    seen(history, [s for s in range(0, 7200) if not 1810 <= s < 1830 and not 5000 <= s < 5400],
         lambda s: 90.0 if s == 500 else 10.0 + s % 2)
    history.flush(now=NOW + 7200)
    for start, end in ((-7200, 7200), (-86400 * 40, 7200)):
        points = drawn(tmp_path, history, start, end)
        assert max(p[3] for p in points if p) == 90 and min(p[2] for p in points if p) == 10
        assert points[-1][0] == pytest.approx(NOW + 7200, abs=61)
        found = [p for p in points if p and p[0] > NOW + 5400]
        assert all(p[1] == pytest.approx(10.5, abs=0.02) for p in found)
    # The times of the gaps are exact although the values are for whole minutes.
    assert gaps(drawn(tmp_path, history, -7200, 7200)) == [(1809, 1830), (4999, 5400)]


def test_minutes_stay_when_the_readings_are_gone(tmp_path):
    history = open_history(tmp_path / "h.sqlite3")
    seen(history, range(0, 600))
    history.flush(now=NOW + 700)
    with sqlite3.connect(tmp_path / "h.sqlite3") as db:
        db.execute("DELETE FROM sample")
    points = Trends(tmp_path / "t.sqlite3").window(history, [(None, None, "n:a/rate:3")], NOW, NOW + 3600,
                                                   NOW + 40 * 86400)
    assert {p[1] for p in points} == {10} and points[0][0] == NOW and points[-1][0] == pytest.approx(NOW + 600, abs=1)


def test_a_channel_is_followed_within_a_chosen_time(tmp_path, history):
    for second in range(600):
        history.observe_catalog({name: {**board({3: value}), "read_at": {"": (NOW + second) * 1000}}
                                 for name, value in (("n:a", 10), ("n:b", 90))}, now=NOW + second)
    history.flush(now=NOW + 600)
    points = drawn(tmp_path, history, 0, 600, ((NOW + 100, NOW + 300, "n:a/rate:3"), (NOW + 300, None, "n:b/rate:3")))
    assert None not in points and points[0][0] == NOW + 100
    assert {p[1] for p in points if p[0] < NOW + 299} == {10} and {p[1] for p in points if p[0] > NOW + 301} == {90}


def test_changes_are_thinned_to_the_last_of_each_step(tmp_path):
    """Numbers of nodes that send no times are written when they change, for example those of older files."""
    history = open_history(tmp_path / "h.sqlite3")
    for second in range(0, 7200, 10):
        history.observe_catalog({"n:a": board({3: float(second)})}, now=NOW + second)
    history.flush(now=NOW + 7200)
    points = drawn(tmp_path, history, -86400, 7200)
    assert gaps(points) == [] and len(points) < 80
    assert points[-1][1] == pytest.approx(7190, abs=180)  # no more than a step late


def test_chosen_time_on_a_node(nodes, tmp_path):  # noqa: F811
    for name, more in (("N", {"monitor_db": str(tmp_path / "m.sqlite3")}), ("M", {})):  # M keeps no history
        node = nodes(name, node_id=name, device_plugin="counter", **more)
        layout = http("GET", node.url + "/api/summary/layout")[1]
        layout["pages"][0]["cards"] = [{"source": "graph", "options": {"series": [f"{name}:counter/count"]}}]
        assert http("PUT", node.url + "/api/summary/layout", layout)[0] == 200

        def body(start, end):
            return http("GET", f"{node.url}/api/trends?series={name}:counter/count&start={start}&end={end}")
        now = time.time()
        found = wait_for(lambda: (got := body(now - 60, now + 60))[1]["series"][f"{name}:counter/count"] and got[1], 40)
        assert found["span"] == 120 and found["now"] == now + 60 and found["complete"]
        assert not body(now - 900, now - 600)[1]["series"][f"{name}:counter/count"]
        for start, end in ((5, 5), (9, 5), (0, 400 * 86400)):
            assert body(start, end)[0] == 422
        assert http("GET", f"{node.url}/api/trends?series=x&start=5")[0] == 422
