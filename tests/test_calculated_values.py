"""Calculated values, their integrals, the readings they use, and the trends behind the graphs."""
import json

import pytest

import devices.calculated_values.plugin as plugin
from devices.calculated_values.formula import Formula
from devices.readings import Readings, Unavailable, device_readings, module
from devices.registry import PLUGINS
from devices.summary import engineering
from tests.test_tree import NodeProcess, http, wait_for
from trends import Trends


def entry(plugin_id, monitors, connected=True):
    return {"plugin": {"plugin_id": plugin_id}, "connected": connected, "monitors": monitors}


def board(rates, connected=True):
    return entry("amaneq", {"amaneq": {"channels": [{"channel": c, "rate": r, "count": 1} for c, r in rates.items()]}},
                 connected)


def daq(run, state="RUNNING"):
    return entry("nestdaq", {"nestdaq": {"online": True, "summary": state, "latest_run_number": str(run)}})


def calculate(text, **values):
    def missing(*_):
        raise Unavailable("missing")
    return Formula(text).evaluate(missing, values.__getitem__)


def test_formula_operations():
    assert calculate("(1 + 2) * 3 - 4 / 8 + 7 % 4") == 11.5
    assert calculate("min(3, a) + max(1, 2) + abs(-5)", a=2) == 9
    assert calculate("(a > 0) + 2 * (b > 0) + (1 << 3 | 1) & 7", a=5, b=0) == 2
    assert calculate("a and not b", a=2, b=0) == 1
    assert calculate("pick(a, 10, 20)", a=1) == 20


@pytest.mark.parametrize("text", [
    "", "1 +", "__import__('os').name", "a.b", "a[0]", "2 ** 9", "'x'", "True", "rate(3)", "rate(a, 3)", "lambda: 1",
    "min(1)", "a > 0 & b > 0", "max(*a)", "f'{a}'", "rate('n:a', x=1)", "1e999", "a" * 2001, "+".join(["1"] * 400)])
def test_formula_refuses_everything_else(text):
    with pytest.raises(ValueError):
        Formula(text)


@pytest.mark.parametrize("text", ["1 / a", "1 % a", "pick(9, 1, 2)", "pick(0.5, 1, 2)", "1 << 65", "1.5 & 1",
                                  "1e200 * 1e200", " * ".join(["10000000000"] * 40)])
def test_formula_without_a_result(text):
    with pytest.raises(Unavailable):
        calculate(text, a=0)


def test_engineering_prefixes():
    assert engineering(12345.0, "nA") == "12.35 µA"
    assert engineering(0.5, "nA") == "500.0 pA"
    assert engineering(999.0, "nC") == "999.0 nC"
    assert engineering(1000.0, "nA") == "1.000 µA"
    assert engineering(0, "nA") == "0 nA"
    assert engineering(1234567.0, "回") == "1,234,567 回"
    assert engineering(None, "nA") == "—"


def test_readings_of_fresh_plugins_and_disconnected_devices():
    for name in PLUGINS:
        if module(name):
            assert isinstance(device_readings(entry(name, json.loads(json.dumps(PLUGINS[name]().monitors())))), dict)
    readings = Readings({"n:a": board({3: 5.0, 4: None}), "n:lost": board({3: 5.0}, connected=False)})
    assert readings.value("n:a", "rate:3") == 5.0
    for device_id, key in (("n:a", "rate:4"), ("n:a", "rate:5"), ("n:lost", "rate:3"), ("n:none", "rate:3")):
        with pytest.raises(Unavailable):
            readings.value(device_id, key)


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(plugin, "monotonic", lambda: now[0])
    monkeypatch.setattr(plugin, "time", lambda: now[0])
    return now


def look(device, clock, catalog, seconds=1.0):
    clock[0] += seconds
    device.observe(catalog, "n:calc")
    return {item["id"]: item for item in device.items}


def beam_device(nestdaq=""):
    device = plugin.create_device()
    device.use(plugin.beam_current("n:a", [6, 7, 8, 9], 35, nestdaq))
    return device


def lines(index, rate):
    """Scaler rates for a range: the lines carry 15 - index, and a line that is on counts."""
    code = 15 - index
    return {**{6 + bit: 1e6 if code >> bit & 1 else 0.0 for bit in range(4)}, 35: rate}


def test_beam_current_in_every_range(clock):
    device = beam_device()
    # The table of ShowBeamIntensity.vue: 2, 6, ... 600 nA, the same in uA, then 2, 6, 20 mA.
    table = [scale * unit for unit in (1, 1e3) for scale in (2, 6, 20, 60, 200, 600)] + [2e6, 6e6, 2e7]
    for index, scale in enumerate(table):
        items = look(device, clock, {"n:a": board(lines(index, 500.0))})
        assert items["beam_range"]["value"] == scale
        assert items["beam_current"]["value"] == pytest.approx(0.5 * scale)
    items = look(device, clock, {"n:a": board(lines(15, 500.0))})  # all lines off: no such range
    assert items["beam_range"]["value"] is None and items["beam_current"]["value"] is None
    assert "pick" in items["beam_current"]["error"]


def test_charge_follows_the_run(clock):
    device = beam_device("n:daq")
    beam = board(lines(4, 1000.0))  # 200 nA
    look(device, clock, {"n:a": beam, "n:daq": daq(7, "READY")})
    assert look(device, clock, {"n:a": beam, "n:daq": daq(7, "READY")})["beam_charge"]["value"] == 0
    for _ in range(3):
        charge = look(device, clock, {"n:a": beam, "n:daq": daq(7)})["beam_charge"]
    assert charge["value"] == pytest.approx(600) and charge["counting"] and charge["missing_seconds"] == 0
    # The sum stays while the board is away, and the gap is counted.
    charge = look(device, clock, {"n:a": board({}, connected=False), "n:daq": daq(7)}, 2)["beam_charge"]
    assert charge["value"] == pytest.approx(600) and charge["missing_seconds"] == 2 and charge["error"]
    # A long pause of the node itself is a gap, not two minutes of the present current.
    charge = look(device, clock, {"n:a": beam, "n:daq": daq(7)}, 120)["beam_charge"]
    assert charge["value"] == pytest.approx(600) and charge["missing_seconds"] == 122
    charge = look(device, clock, {"n:a": beam, "n:daq": daq(8)})["beam_charge"]
    assert charge["value"] == pytest.approx(200) and charge["missing_seconds"] == 0
    assert charge["previous"]["value"] == pytest.approx(600) and charge["previous"]["missing_seconds"] == 122


def test_charge_is_not_given_to_a_run_that_may_have_ended(clock):
    device = beam_device()
    device.use([{**entry, "reset_expr": "run_number('n:daq')"} if entry["integral"] else entry
                for entry in device.definitions])
    beam = board(lines(4, 1000.0))
    look(device, clock, {"n:a": beam, "n:daq": daq(7)})
    look(device, clock, {"n:a": beam, "n:daq": daq(7)})
    charge = look(device, clock, {"n:a": beam, "n:daq": {**daq(7), "connected": False}}, 3)["beam_charge"]
    assert charge["value"] == pytest.approx(200) and charge["missing_seconds"] == 3 and charge["error"]
    charge = look(device, clock, {"n:a": beam, "n:daq": daq(8)})["beam_charge"]
    assert charge["value"] == pytest.approx(200) and charge["previous"]["value"] == pytest.approx(200)


def test_frequent_looks_do_not_count_twice(clock):
    device = beam_device()
    catalog = {"n:a": board(lines(0, 1000.0))}
    look(device, clock, catalog)
    for _ in range(40):
        items = look(device, clock, catalog, 0.25)
    assert items["beam_charge"]["value"] == pytest.approx(20)


def test_sum_survives_a_restart(clock):
    device = beam_device()
    catalog = {"n:a": board(lines(0, 1000.0))}
    for _ in range(4):
        look(device, clock, catalog)
    stored = json.loads(json.dumps(device.settings()))
    clock[0] += 60
    again = plugin.create_device()
    again.restore_settings(stored)
    look(again, clock, catalog)
    charge = look(again, clock, catalog)["beam_charge"]
    assert charge["value"] == pytest.approx(8) and charge["missing_seconds"] == 60


def test_definitions_are_checked():
    device = plugin.create_device()
    device.use([{"id": "a", "expr": "1"}, {"id": "b", "expr": "a + 1"}])
    for bad in ([{"id": "A", "expr": "1"}], [{"id": "min", "expr": "1"}], [{"id": "a", "expr": "c"}],
                [{"id": "a", "expr": "b"}, {"id": "b", "expr": "a"}], [{"id": "a", "expr": "1"}] * 2,
                [{"id": "a", "expr": "1", "other": 1}]):
        with pytest.raises(ValueError):
            device.use(bad)
    assert [entry["id"] for entry in device.definitions] == ["a", "b"]


S = [(None, None, "s")]


def test_trends_keep_gaps_and_survive_a_restart(tmp_path):
    trends = Trends(tmp_path / "t.sqlite3")
    for second in range(600):
        trends.record({"s": float(second)} if not 200 <= second < 300 else {}, 10000 + second)
    trends.flush(10600)
    recent = trends.snapshot(["s"])
    points = trends.points(S, recent, 600, 10600)
    assert points.count(None) == 1 and points[0][1] == 0.5 and points[-1][3] == 599
    trends.finish(10600)
    again = Trends(tmp_path / "t.sqlite3")
    for span in (600, 86400):
        points = again.points(S, {"s": []}, span, 10610)
        assert points.count(None) == 1 and points[-1][3] == 599
        assert min(point[2] for point in points if point) <= 10
    assert trends.points(S, trends.snapshot(["s"]), 86400, 10600)[-1][3] == 599
    assert again.points([(None, None, "other")], {"other": []}, 600, 10610) == []


def test_calculated_values_on_a_node(tmp_path):
    node = NodeProcess(tmp_path, "n")
    try:
        assert http("PUT", node.url + "/api/config", {
            "node_id": "n", "parent_ws": "", "device_plugin": "counter", "device_instances": ["c"],
            "management_plugins": {"calc": "calculated_values"}})[0] == 200

        def operate(name, **parameters):
            return http("POST", node.url + "/api/devices/n:calc/operations", {"operation": name, "parameters": parameters})
        assert operate("save_value", id="twice", label="2倍", unit="Hz", expr="2 * rate('n:c')")[0] == 200
        assert operate("save_value", id="sum", expr="twice", integral=True)[0] == 200
        assert operate("save_value", id="bad", expr="open('x')")[0] == 200  # a device called x may come later
        assert operate("save_value", id="bad", expr="nothing")[0] != 200
        assert operate("delete_value", id="twice")[0] != 200  # still used by the sum
        assert operate("try_formula", expr="twice / 0")[1] == {"value": None, "error": "0 で割っています"}

        def shown():
            cards = http("GET", node.url + "/api/summary")[1]["cards"]
            tiles = next((card["blocks"][0].get("items", []) for card in cards if card["title"] == "計算値"), [])
            return tiles if len(tiles) == 3 and tiles[1]["value"] not in ("—", "0") else None
        tiles = wait_for(shown)
        assert tiles[0]["title"] == "2倍" and tiles[2]["value"] == "—"
        readings = {item["device_id"]: item["readings"] for item in http("GET", node.url + "/api/readings")[1]}
        assert {"rate", "count"} == {item["key"] for item in readings["n:c"]}

        # A saved graph records what it shows; calculated values are recorded without one.
        layout = http("GET", node.url + "/api/summary/layout")[1]
        layout["pages"][0]["cards"] = [{"source": "graph", "options": {"series": ["n:c/rate"], "span": 600}}]
        assert http("PUT", node.url + "/api/summary/layout", layout)[0] == 200
        block = http("GET", node.url + "/api/summary")[1]["cards"][0]["blocks"][0]
        assert block == {"type": "graph", "span": 600, "limits": {},
                         "series": [{"id": "n:c/rate", "label": "c レート", "unit": "Hz"}]}
        trends = wait_for(lambda: (body := http("GET", node.url + "/api/trends?span=600&series=n:c/rate"
                                                "&series=n:calc/value:twice")[1])["series"]["n:c/rate"] and body)
        assert trends["series"]["n:calc/value:twice"][-1][1] == 2 * trends["series"]["n:c/rate"][-1][1]
    finally:
        node.stop()
