"""Graphs from the monitor history: values recorded before anyone asked for a graph of them."""
from datetime import datetime, timezone

import pytest

import trends as trends_module
from devices.readings import (Readings, channel_readings, channel_series, device_readings, finite, module, sources,
                              stored, stored_key)
from devices.registry import PLUGINS
from tests.test_calculated_values import board, daq, entry
from tests.test_tree import http, nodes, wait_for  # noqa: F401
from trends import Trends, means
from value_history import ValueHistory


def moment(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc)


def points(trends, history, series, span, now, channels=None):
    parts = [(start, end, f"{device}/{key}") for start, end, device, key in sources(series, channels or {})]
    names = [part[2] for part in parts]
    while not trends.fill(history, names, now - span, now):
        pass
    return trends.points(parts, trends.snapshot(names), span, now)


def test_every_reading_is_found_in_the_history(tmp_path):
    item = {"value": -1499.8, "unit": "V"}
    devices = {
        "n:amaneq": entry("amaneq", {"amaneq": {"channels": [{"channel": 3, "rate": 5.5, "count": 7}],
                                                "xadc": {"base": {"temperature": 51.5}}}}),
        "n:counter": entry("counter", {"count": {"rate": 2, "count": 9}}),
        "n:rph034": entry("rph034", {"rph034": {"channels": [
            {"channel": 1, "label": "PMT", "voltage": 1500, "current": 12, "set_voltage": 1510}]}}),
        "n:iseg": entry("iseg", {"iseg": {"online": True, "modules": [{"line": "0", "address": "1", "channels": {"3": {
            "Status.voltageMeasure": {"value": "-1.4998", "unit": "kV"}, "Control.voltageSet": item,
            "Status.currentMeasure": {"value": 420, "unit": "nA"}}}}]}}),
        "n:nestdaq": entry("nestdaq", {"nestdaq": {
            "online": True, "summary": "RUNNING", "latest_run_number": "2935", "services": [
                {"service": "a/b%:c", "instances": [{"instance": "x-0", "mb_in": None, "mb_out": 1.5},
                                                    {"instance": "x-1", "mb_in": 2, "mb_out": 2.5}]}]}}),
        "n:calculated_values": entry("calculated_values", {"values": {"items": [
            {"id": "beam", "label": "Beam", "unit": "nA", "value": 1.25, "error": None}]}}),
    }
    assert {info["plugin"]["plugin_id"] for info in devices.values()} == {
        name for name in PLUGINS if module(name)}
    history = ValueHistory(tmp_path / "h.sqlite3")
    history.observe_catalog(devices, now=100)
    history.flush(now=130)
    for device_id, info in devices.items():
        found = device_readings(info)
        assert found
        for key, (_, _, value) in found.items():
            assert finite(value)
            places = stored(key)
            past = history.past(device_id, {i for p in places for i in (p.item, p.online) if i}, 100, 130)
            found_again = means(past, places)
            assert [row[0] for row in found_again] == [100, 110, 120], (device_id, key)
            assert all(row[1:] == pytest.approx((value,) * 3) for row in found_again), (device_id, key)
    # What an instrument last said does not count while it is offline.
    devices["n:iseg"]["monitors"]["iseg"]["online"] = False
    history.observe_catalog(devices, now=140)
    history.flush(now=160)
    places = stored("voltage:0/1/3")
    past = history.past("n:iseg", {i for p in places for i in (p.item, p.online) if i}, 100, 160)
    assert [row[0] for row in means(past, places)] == [100, 110, 120, 130]


def test_graph_starts_before_it_was_asked_for(tmp_path, monkeypatch):
    monkeypatch.setattr(trends_module, "CHUNK", 1000)
    history, trends = ValueHistory(tmp_path / "h.sqlite3"), Trends(tmp_path / "t.sqlite3")
    history.observe_catalog({"n:a": board({3: 10})}, now=10_000)
    history.observe_catalog({"n:a": board({3: 30})}, now=11_005)  # held for 1005 s without a new row
    history.observe_catalog({"n:a": board({3: 30}, connected=False)}, now=12_000)
    history.observe_catalog({"n:a": board({3: 50})}, now=12_500)
    history.flush(now=13_000)
    found = points(trends, history, "n:a/rate:3", 3600, 13_000)
    assert found.count(None) == 1 and 10_000 <= found[0][0] < 10_020
    assert [p[1] for p in found if p and 10_990 < p[0] < 11_020] == [10, 20, 30]
    assert min(p[2] for p in found if p) == 10 and found[-1][1:] == [50, 50, 50]
    gap = found.index(None)
    assert found[gap - 1][0] < 12_000 and found[gap + 1][0] >= 12_500
    # Later requests only add what is new, and a restarted node starts a period of its own.
    history.flush(now=13_100)
    assert points(trends, history, "n:a/rate:3", 3600, 13_100)[-1][0] > 13_080
    history = ValueHistory(tmp_path / "h.sqlite3")
    history.observe_catalog({"n:a": board({3: 70})}, now=13_300)
    history.flush(now=13_400)
    found = points(trends, history, "n:a/rate:3", 3600, 13_400)
    assert found.count(None) == 2 and found[-1][1] == 70
    assert points(trends, history, "n:b/rate:3", 3600, 13_400) == []


def test_seconds_in_memory_win_over_the_history(tmp_path):
    history, trends = ValueHistory(tmp_path / "h.sqlite3"), Trends(tmp_path / "t.sqlite3")
    history.observe_catalog({"n:a": board({3: 10})}, now=10_000)
    history.flush(now=10_600)
    for second in range(300, 600):
        trends.record({"n:a/rate:3": 10.0 + second % 2}, 10_000 + second)
    trends.flush(10_600)
    found = points(trends, history, "n:a/rate:3", 600, 10_600)
    assert None not in found and found[0][0] < 10_010 and found[0][3] == 10
    assert max(p[3] for p in found if p[0] > 10_310) == 11 and len(found) > 150
    after_restart = Trends(tmp_path / "t.sqlite3")
    assert max(p[3] for p in points(after_restart, history, "n:a/rate:3", 600, 10_600)) == 11


def test_a_channel_is_followed_to_its_new_module(tmp_path):
    history, trends = ValueHistory(tmp_path / "h.sqlite3"), Trends(tmp_path / "t.sqlite3")
    catalog = {"n:a": board({3: 10, 4: 11}), "n:b": board({5: 90}), "n:daq": daq(1)}
    history.observe_catalog(catalog, now=10_000)
    history.flush(now=11_000)
    history.assign("E/1", "beam", "n:a", "amaneq/channels/3", moment(10_100))
    history.assign("E/1", "beam", "n:b", "amaneq/channels/5", moment(10_500))
    history.assign("E/1", "one", "n:a", "amaneq/channels/4/rate", moment(10_100))
    found = channel_readings(Readings(catalog), history.channels)
    assert set(found) == {("E/1", "beam", "rate", "n:b", "rate:5"), ("E/1", "beam", "count", "n:b", "count:5"),
                          ("E/1", "one", "", "n:a", "rate:4")}
    drawn = [p for p in points(trends, history, "channel/E%2F1/beam/rate/rate", 1000, 11_000, history.channels) if p]
    assert 10_100 <= drawn[0][0] < 10_120
    assert {p[1] for p in drawn if p[0] < 10_490} == {10} and {p[1] for p in drawn if p[0] > 10_510} == {90}
    assert ValueHistory(tmp_path / "h.sqlite3").channels == history.channels
    assert sources("channel/E%2F1/nothing/rate/rate", history.channels) == []
    # An instance of a service is not the sum that the reading of the service shows.
    assert stored_key("nestdaq/services/a/instances/0/mb_in", "mb_in") is None
    assert stored_key("iseg/modules/0:1/channels/3/Status.voltageMeasure/value", "voltage") == "voltage:0/1/3"


def test_the_start_of_an_assignment_can_be_changed(tmp_path):
    history, trends = ValueHistory(tmp_path / "h.sqlite3"), Trends(tmp_path / "t.sqlite3")
    history.observe_catalog({"n:a": board({0: 10, 1: 20})}, now=10_000)
    history.flush(now=11_000)

    def periods():
        return [(start, end, item[-1]) for start, end, _, item in history.channels["E", "x"]]

    def first():
        return points(trends, history, "channel/E/x/rate/rate", 1000, 11_000, history.channels)[0][0]
    history.assign("E", "x", "n:a", "amaneq/channels/0", moment(10_900))
    assert first() >= 10_900
    history.move_start("E", "x", moment(10_900), moment(10_100))
    assert periods() == [(10_100, None, "0")] and 10_100 <= first() < 10_120
    # The one before ends where the next one begins, in both directions.
    history.assign("E", "x", "n:a", "amaneq/channels/1", moment(10_800))
    history.move_start("E", "x", moment(10_800), moment(10_500))
    assert periods() == [(10_100, 10_500, "0"), (10_500, None, "1")]
    history.move_start("E", "x", moment(10_500), moment(10_600))
    assert periods() == [(10_100, 10_600, "0"), (10_600, None, "1")]
    for old, new in ((10_600, 10_100), (10_100, 10_600), (10_555, 10_200)):
        with pytest.raises(ValueError):
            history.move_start("E", "x", moment(old), moment(new))
    assert periods() == [(10_100, 10_600, "0"), (10_600, None, "1")]


def test_input_and_output_of_a_service_stay_apart_in_a_channel(tmp_path):
    history = ValueHistory(tmp_path / "h.sqlite3")
    catalog = {"n:daq": daq(1)}
    catalog["n:daq"]["monitors"]["nestdaq"]["services"] = [
        {"service": "a", "instances": [{"instance": "a-0", "mb_in": 1, "mb_out": 2}]}]
    history.observe_catalog(catalog, now=100)
    history.flush(now=200)
    history.assign("E", "sum", "n:daq", "nestdaq/services/a/instances", moment(110))
    history.assign("E", "all", "n:daq", "nestdaq/services/a", moment(110))
    found = channel_readings(Readings(catalog), history.channels)
    assert len(found) == 4
    for experiment, logical, part, device_id, key in found:
        series = channel_series(experiment, logical, part, key)
        assert [source[2:] for source in sources(series, history.channels)] == [(device_id, key)]


def test_graph_of_a_value_nobody_had_picked(nodes, tmp_path):  # noqa: F811
    node = nodes("N", node_id="N", monitor_db=str(tmp_path / "m.sqlite3"), device_plugin="counter",
                 management_plugins={"map": "experiment_map"})
    device = wait_for(lambda: next((name for name in node.devices() if name != "N:map"), None))

    def drawn(series):
        body = http("GET", f"{node.url}/api/trends?span=600&series={series}")[1]
        return body["complete"] and body["series"][series]
    wait_for(lambda: (found := drawn(f"{device}/count")) and found[-1][1] > 0, 40)
    status, body = http("POST", node.url + "/api/devices/N:map/operations", {"operation": "assign", "parameters": {
        "experiment_id": "E1", "logical_channel": "beam", "device_id": device, "item": "count",
        "valid_from": "2026-01-01T00:00:00+09:00"}})
    assert status == 200, body
    names = http("GET", node.url + "/api/readings?channels=true")[1][0]
    assert names["device_id"] == "channel" and {r["key"] for r in names["readings"]} == {"E1/beam/rate/rate", "E1/beam/count/count"}
    assert all(r["device_id"] != "channel" for r in http("GET", node.url + "/api/readings")[1])
    assert drawn("channel/E1/beam/count/count")
    status, body = http("POST", node.url + "/api/devices/N:map/operations", {"operation": "move_start", "parameters": {
        "experiment_id": "E1", "logical_channel": "beam", "valid_from": "2025-12-31T15:00:00+00:00",
        "new_valid_from": "2026-01-02T00:00:00+09:00"}})
    assert status == 200 and "2026-01-01T15:00:00+00:00" in str(body), body
