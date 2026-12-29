"""When values were read: stamped where the device is, passed on unchanged, and kept as periods."""
import asyncio
import json
import sqlite3
import time
from contextlib import closing

import pytest
import websockets

import protocol
from devices.base import BaseDevice
from node import Node
from tests.histories import VALUES, open_history
from tests.test_tree import nodes, wait_for  # noqa: F401


def query(path, sql, *parameters):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(sql, parameters).fetchall()


LOG = f"SELECT item, at_ms, value FROM ({VALUES}) ORDER BY at_ms, item"
KINDS = {"hv": "change"}
PERIODS = "SELECT read_group, from_ms, until_ms FROM read_period ORDER BY read_group, from_ms"


@pytest.fixture
def history(tmp_path):
    history = open_history(tmp_path / "h.sqlite3")
    history.path = tmp_path / "h.sqlite3"
    observe = history.observe
    history.observe = lambda *values, **more: observe(*values, **{"kinds": KINDS, **more})
    return history


def hv(volts, online=True):
    return {"hv": {"online": online, "v": volts}}


def test_rows_have_the_time_of_the_reading_and_unchanged_values_extend_the_period(history):
    for second in range(1, 6):
        history.observe("n:d", hv(100 if second < 4 else 101), now=second + .5,
                        read_at={"": second * 1000 + 20, "hv/v": second * 1000})
    history.flush(now=6)
    assert query(history.path, LOG) == [("hv/v", 1000, 100), ("hv/online", 1020, 1), ("hv/v", 4000, 101)]
    assert query(history.path, PERIODS) == [("", 1020, 5020), ("hv/v", 1000, 5000)]


def test_not_read_is_not_the_same_as_unchanged(history):
    for second in [*range(1, 11), *range(60, 71)]:
        history.observe("n:d", hv(100), now=second, read_at={"": second * 1000, "hv/v": second * 1000})
    history.flush(now=70)
    assert query(history.path, PERIODS)[2:] == [("hv/v", 1000, 10000), ("hv/v", 60000, 70000)]
    assert [row for row in query(history.path, LOG) if row[0] == "hv/v"] == [("hv/v", 1000, 100), ("hv/v", 60000, 100)]
    assert history.past("n:d", ["hv/v"], 0, 80) == [(1, 10.001, {"hv/v": 100}), (60, 70.001, {"hv/v": 100})]
    assert history.past("n:d", ["hv/v"], 30, 65) == [(60, 65, {"hv/v": 100})]


def test_reading_fails_while_the_node_goes_on(history):
    for second in range(1, 101):
        history.observe("n:d", hv(100, online=second <= 20), now=second,
                        read_at={"": second * 1000, "hv/v": min(second, 20) * 1000})
    history.flush(now=100)
    assert query(history.path, PERIODS) == [("", 1000, 100000), ("hv/v", 1000, 20000)]
    assert ("hv/online", 21000, 0) in query(history.path, LOG)
    assert history.past("n:d", ["hv/v"], 0, 100) == [(1, 20.001, {"hv/v": 100})]
    # Just waiting for the next reading is not a gap.
    assert history.past("n:d", ["hv/online"], 0, 100)[-1] == (21, 100, {"hv/online": 0})


def test_long_intervals_are_not_gaps(history):
    for second in range(0, 3000, 60):
        history.observe("n:slow", hv(1), now=second, read_at={"": second * 1000})
    for second in range(0, 6000, 600):
        history.observe("n:slower", hv(1), now=second, read_at={"": second * 1000})
    history.flush(now=6000)
    assert query(history.path, "SELECT from_ms, until_ms FROM read_period WHERE device_id = 'n:slow'") == [(0, 2940000)]
    # The interval has to be seen once.
    assert query(history.path, "SELECT from_ms, until_ms FROM read_period WHERE device_id = 'n:slower'") == [
        (0, 0), (600000, 5400000)]


def test_a_change_without_a_reading_and_a_disconnection(history):
    history.observe("n:d", {"hv": {"label": "a", "v": 1}}, now=100, read_at={"": 100_000, "hv": 10_000})
    history.observe("n:d", {"hv": {"label": "b", "v": 1}}, now=200, read_at={"": 200_000, "hv": 10_000})
    history.observe("n:d", None, now=300)
    # Back before the next reading, so with the time of the old one.
    history.observe("n:d", {"hv": {"label": "b", "v": 1}}, now=301, read_at={"": 301_000, "hv": 10_000})
    history.flush(now=302)
    assert [row for row in query(history.path, LOG) if row[0] == "hv/label"] == [
        ("hv/label", 10_000, "a"), ("hv/label", 200_000, "b"), ("hv/label", 200_001, None), ("hv/label", 301_000, "b")]


def test_a_new_period_starts_with_the_new_value_only(history):
    history.observe("n:d", hv(1), now=1, read_at={"": 1000, "hv/v": 1000})
    history.observe("n:d", hv(1), now=2, read_at={"": 2000, "hv/v": 2000})
    history.observe("n:d", hv(2), now=500, read_at={"": 500_000, "hv/v": 500_000})
    history.flush(now=501)
    assert query(history.path, LOG) == [("hv/online", 1000, 1), ("hv/v", 1000, 1),
                                        ("hv/online", 500_000, 1), ("hv/v", 500_000, 2)]


def test_a_clock_set_back(history):
    for step, at in enumerate((*range(1000, 1010), *range(500, 520))):
        history.observe("n:d", hv(at // 1000), now=1000 + step, read_at={"": at * 1000})
    history.flush(now=2000)
    assert query(history.path, PERIODS) == [("", 500_000, 519_000), ("", 1_000_000, 1_009_000)]
    assert ("hv/v", 500_000, 0) in query(history.path, LOG)


def test_an_outage_is_not_the_usual_interval(history):
    for second in (1, 2, 100, 101, 120, 121):
        history.observe("n:d", hv(1), now=second, read_at={"": second * 1000})
    history.flush(now=121)
    assert query(history.path, PERIODS) == [("", 1000, 2000), ("", 100_000, 101_000), ("", 120_000, 121_000)]


def test_a_longer_interval_is_learned(history):
    for second in (1, 2, 3, *range(60, 660, 60)):
        history.observe("n:d", hv(1), now=second, read_at={"": second * 1000})
    history.flush(now=600)
    assert query(history.path, PERIODS) == [("", 1000, 3000), ("", 60_000, 60_000), ("", 120_000, 600_000)]


def test_values_read_before_the_session_are_found(history):
    history.observe("n:a", hv(1), now=2, read_at={"": 2000})
    history.observe("n:b", hv(5), now=2, read_at={"": 1000})
    history.flush(now=2)
    history.observe("n:c", hv(7), now=9, read_at={"": 500})  # seen later still
    history.flush(now=10)
    assert history.past("n:b", ["hv/v"], 0, 10)[0][2] == {"hv/v": 5}


def test_unchanged_values_are_found_after_a_quick_restart(history):
    history.observe("n:d", hv(1), now=100, read_at={"": 100_000})
    history.flush(now=130)
    again = open_history(history.path)
    for second in range(135, 400, 5):  # the first reading is from before the restart
        again.observe("n:d", hv(1), now=second, read_at={"": max(100, (second // 60) * 60) * 1000}, kinds=KINDS)
    again.flush(now=400)
    assert again.past("n:d", ["hv/v"], 200, 390) == [(200, 390, {"hv/v": 1})]


def test_schema():
    good = {"type": "read_times", "v": 2, "device_id": "a:b", "read_at": {"": 1}}
    assert protocol.validate(good) == good
    for bad in ({"": -1}, {"": 1.5}, {"": True}, {"": 2**60}, [1]):
        with pytest.raises(protocol.ProtocolError):
            protocol.validate({**good, "read_at": bad})
        with pytest.raises(protocol.ProtocolError):
            protocol.validate({"type": "monitor", "v": 2, "device_id": "a:b", "monitors": {}, "read_at": bad})
    info = {"connected": True, "plugin": {}, "monitors": {}, "read_at": {"": 1}}
    assert protocol.catalog_diff(protocol.catalog_metadata({"d": info}), {"d": {**info, "read_at": {"": 2}}}) == ({}, {}, [])


def test_times_of_a_plugin():
    class Device:
        def read_times(self):
            return {"x": 1.5}
    assert Node.read_times(Device())["x"] == 1500 and "" in Node.read_times(Device())
    Device.read_times = lambda self: {"x": "never"}
    assert list(Node.read_times(Device())) == [""]
    assert list(Node.read_times(object())) == [""]
    assert BaseDevice.read_times(None) == {}


OLD = ["catalog_delta", "topology"]
ENTRY = {"id": "C:dev", "connected": True, "state": "healthy", "plugin": {"entry": "dev.js", "revision": "r"},
         "assets": {"dev.js": ""}, "monitors": {"hv": {"v": 1}}}


@pytest.mark.parametrize("mode", ["change", "periodic"])
def test_times_pass_two_nodes_unchanged(nodes, tmp_path, mode):  # noqa: F811
    path = tmp_path / "m.sqlite3"
    root = nodes("R", node_id="R", monitor_db=str(path), monitor_mode=mode, monitor_interval="1")
    middle = nodes("M", node_id="M", parent_ws=root.ws)
    start = round(time.time() * 1000) - 60_000  # a clock that is a minute behind

    async def child():
        async with websockets.connect(middle.ws) as ws:
            await ws.send(protocol.encode("hello", node_id="C", subtree=["C"], features=list(protocol.FEATURES)))
            assert "read_times" in json.loads(await ws.recv())["features"]
            await ws.send(protocol.encode("catalog", seq=1, devices={"C:dev": {**ENTRY, "read_at": {"": start}}}))
            for step in range(1, 6):
                await asyncio.sleep(1)
                await ws.send(protocol.encode("read_times", device_id="C:dev", read_at={"": start + step * 1000}))
            await asyncio.sleep(1)
            await ws.send(protocol.encode("monitor", device_id="C:dev", monitors={"hv": {"v": 2}},
                                          read_at={"": start + 6000}))
            await asyncio.sleep(7)
    asyncio.run(child())
    rows = query(path, "SELECT at_ms - ?, value FROM ("+VALUES+") WHERE device_id='C:dev' AND item='hv/v' ORDER BY at_ms", start)
    assert rows[0][0] % 1000 == 0 and rows[0][1] == 1
    assert (6000, 2) in rows
    (since, until), = query(path, "SELECT from_ms - ?, until_ms - ? FROM read_period WHERE device_id='C:dev'", start, start)
    assert since <= 3000 and until == 6000


def test_older_child_and_older_parent(nodes, tmp_path):  # noqa: F811
    path = tmp_path / "m.sqlite3"
    root = nodes("R", node_id="R", monitor_db=str(path))

    async def old_child():
        async with websockets.connect(root.ws) as ws:
            await ws.send(protocol.encode("hello", node_id="C", subtree=["C"], features=OLD))
            await ws.recv()
            await ws.send(protocol.encode("catalog", seq=1, devices={"C:dev": ENTRY}))
            await asyncio.sleep(7)
    before = time.time() * 1000
    asyncio.run(old_child())
    (at, value), = query(path, "SELECT at_ms, value FROM ("+VALUES+") WHERE device_id='C:dev' AND item='hv/v' AND value NOT NULL")
    assert value == 1 and before <= at <= before + 5000
    (since, until), = query(path, "SELECT from_ms, until_ms FROM read_period WHERE device_id='C:dev'")
    assert since == at and until > since  # as far as the parent can tell

    async def parent(features):
        got = []

        async def serve(ws):
            await ws.recv()
            await ws.send(protocol.encode("welcome", node_id="P", path=["P"], features=features))
            async for raw in ws:
                got.append(json.loads(raw))
        async with websockets.serve(serve, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            child = await asyncio.to_thread(nodes, "N" + str(len(features)), node_id="N",
                                            parent_ws=f"ws://127.0.0.1:{port}/ws/children", device_plugin="rph034")
            await asyncio.sleep(5)
            child.stop()
        return got
    old = asyncio.run(parent(OLD))
    assert any(message["type"] == "catalog" for message in old) and "read_at" not in json.dumps(old)
    assert "read_times" not in [message["type"] for message in old]
    got = asyncio.run(parent(list(protocol.FEATURES)))
    new = [message for message in got if message["type"] == "read_times"]
    assert 2 <= len(new) <= 6 and all(set(message) == {"type", "v", "device_id", "read_at"} for message in new)
