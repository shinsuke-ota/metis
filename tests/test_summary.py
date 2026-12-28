"""Summary page: plugin cards from sample monitor values, and problems on a real node tree."""
import json

import devices.amaneq.summary as amaneq
import devices.iseg.summary as iseg
import devices.nestdaq.summary as nestdaq
import devices.process.summary as process
import devices.rph034.summary as rph034
import summary_page
from devices.registry import PLUGINS
from summary_page import Summary
from tests.test_tree import http, nodes, wait_for  # noqa: F401


def device(name, monitors, state="healthy", connected=True, plugin=None):
    return {"id": name, "name": name, "node": name.split(":")[0], "plugin": plugin, "connected": connected,
            "state": state, "monitors": monitors}


def cells(card, block=0):
    return [row["cells"] for row in card["blocks"][block]["rows"]]


def test_every_plugin_card_builds_from_fresh_monitors():
    """The values a plugin publishes before it reaches any hardware must already make a card."""
    for name, module in summary_page.MODULES.items():
        fresh = device(f"n:{name}", json.loads(json.dumps(PLUGINS[name]().monitors())), "unknown", plugin=name)
        cards = module.cards([fresh])
        assert cards and json.dumps(cards)
        list(module.problems(fresh))
    assert set(summary_page.MODULES) >= {"nestdaq", "amaneq", "iseg", "rph034", "process"}


def nestdaq_monitors(**values):
    instance = {"instance": "S-0", "state": "RUNNING", "cpu": 30.0, "mb_in": 1.5, "mb_out": 2.0}
    return {"nestdaq": {"online": True, "summary": "RUNNING", "run_number": "7", "latest_run_number": "7",
                        "run_start_unix_time": "1000", "auto_run_enabled": True, "auto_run_seconds": 60, "job": None,
                        "services": [{"service": "S", "counts": {"RUNNING": 2},
                                      "instances": [instance, {**instance, "cpu": None, "mb_in": None}]}], **values}}


def test_nestdaq_card_and_problems():
    card, = nestdaq.cards([device("n:daq", nestdaq_monitors())])
    items = {item["label"]: item for item in card["blocks"][0]["items"]}
    assert items["ラン番号"]["value"] == "7"
    assert items["開始からの経過"]["since"] == 1000
    assert items["auto run の切り替えまで"]["until"] == 1060
    assert cells(card, 1) == [["S", [{"badge": "RUNNING", "text": "RUNNING 2"}], "1.5", "4.0", "30 %"]]
    # A lost node must not keep counting up.
    lost, = nestdaq.cards([device("n:daq", nestdaq_monitors(), "unknown", connected=False)])
    assert not any("since" in item or "until" in item for item in lost["blocks"][0]["items"])
    assert lost["blocks"][1]["rows"][0]["stale"]
    failed = device("n:daq", nestdaq_monitors(job={"id": "1", "operation": "start_run", "status": "failed",
                                                   "message": "x"}), "warning")
    assert nestdaq.problems(failed) == [("job:1", "warning", "ラン開始に失敗：x")]


def test_amaneq_busiest_channel_ignores_masked():
    channels = [{"channel": 0, "rate": 10.0}, {"channel": 1, "rate": 999.0}, {"channel": 2, "rate": 20.0},
                {"channel": 3, "rate": None}]
    card, = amaneq.cards([device("n:a", {"amaneq": {"channels": channels, "masked_channels": [1], "hbf_state": True,
                                                    "xadc": {"base": {"temperature": 51.23}}}})])
    assert cells(card)[0][2:] == ["ON", "51.2 ℃", "20 /s (ch 2)"]


def iseg_monitors(count, tripped=()):
    channels = {str(n): {"Status.on": {"value": 1, "unit": ""}, "Error.currentTrip": {"value": int(n in tripped), "unit": ""},
                         "Status.voltageMeasure": {"value": -1.5, "unit": "kV"},
                         "Control.voltageSet": {"value": -1500, "unit": "V"},
                         "Status.currentMeasure": {"value": 0.42, "unit": "uA"}} for n in range(count)}
    return {"iseg": {"online": True, "connection": {"url": "ws://x"}, "policies": {"9:0": {"label": "X1", "group": "MWDC"}},
                     "modules": [{"line": "0", "address": "1", "Status.serialNumber": "9", "channels": channels}]}}


def test_iseg_tiles_and_groups():
    card, = iseg.cards([device("n:hv", iseg_monitors(2, tripped={1}), "warning")])
    first, second = card["blocks"][0]["items"]
    assert (first["title"], first["value"], first["notes"]) == ("X1", "-1,500.0", ["設定 -1,500.0 V", "0.42 µA"])
    assert second["status"] == {"state": "warning", "text": "トリップ"}
    many, = iseg.cards([device("n:hv", iseg_monitors(48, tripped={5}), "warning")])
    assert [row[2] for row in cells(many)] == ["47 / 47", "1 / 1"]
    assert [tile["title"] for tile in many["blocks"][1]["items"]] == ["0/1/5"]
    assert [p[2] for p in iseg.problems(device("n:hv", iseg_monitors(48, tripped={5}), "warning"))] == ["0/1/5 がトリップ"]


def test_process_and_rph034():
    program = {"name": "p", "label": "Monitor", "running": False, "unexpected_exit": True, "exit_code": 139}
    broken = device("n:proc", {"processes": {"processes": [program]}}, "critical")
    assert process.problems(broken) == [("exit:p", "critical", "Monitor が予期せず終了（終了コード 139）")]
    card, = rph034.cards([device("n:r", {"rph034": {"host": "x", "channels": [
        {"channel": 1, "label": "PMT", "set_voltage": 1500, "voltage": 1499, "current": 3}]}})])
    assert cells(card)[0][:5] == ["n:r", "PMT", "1,500", "1,499", "3"]


def test_broken_monitors_fall_back_to_a_plain_card():
    cards = Summary().cards([device("n:a", {"amaneq": {"channels": 5}}, plugin="amaneq")])
    assert cells(cards[0])[0][0] == "n:a"


def test_problem_start_times():
    summary = Summary()
    good, bad = device("n:c", {}), device("n:c", {}, "critical")
    lost = device("n:c", {}, "unknown", connected=False)
    up = {"n": True}
    assert summary.problems([bad], up)[0]["exact"] is False  # already bad when this node started
    assert summary.problems([good], up) == []
    started = summary.problems([bad], up)[0]
    assert started["exact"] and summary.problems([bad], up)[0]["since"] == started["since"]
    gone = summary.problems([lost], {"n": False})
    assert [(p["source"], p["exact"]) for p in gone] == [("n（1 台）", True)]
    assert summary.problems([bad], up)[0]["exact"] is False  # may have started while disconnected


def test_summary_over_the_tree(nodes):  # noqa: F811
    root = nodes("A", node_id="A")
    leaf = nodes("D", node_id="D", parent_ws=root.ws, device_plugin="counter")
    get = lambda: http("GET", root.url + "/api/summary")[1]
    wait_for(lambda: get()["counts"]["healthy"] == 1)
    assert get()["problems"] == []
    http("POST", root.url + "/api/devices/D:counter/operations", {"operation": "set_rate", "parameters": {"rate": 0}})
    problem, = wait_for(lambda: get()["problems"])
    assert (problem["state"], problem["device_id"], problem["exact"]) == ("critical", "D:counter", True)
    leaf.stop()
    data = wait_for(lambda: (d := get())["counts"]["unknown"] == 1 and d)
    assert [p["source"] for p in data["problems"]] == ["D（1 台）"]
    assert [row["stale"] for row in data["cards"][-1]["blocks"][0]["rows"]] == [False, True]


def test_loss_of_a_grandchild_without_devices_is_shown(nodes):  # noqa: F811
    root = nodes("A", node_id="A")
    middle = nodes("B", node_id="B", parent_ws=root.ws)
    leaf = nodes("C", node_id="C", parent_ws=middle.ws)
    get = lambda: http("GET", root.url + "/api/summary")[1]
    wait_for(lambda: len(get()["cards"][-1]["blocks"][0]["rows"]) == 3 and not get()["problems"])
    leaf.stop()
    problem, = wait_for(lambda: get()["problems"])
    assert (problem["source"], problem["state"]) == ("B", "unknown")
    rows = {row["cells"][0]: row["cells"][1]["state"] for row in get()["cards"][-1]["blocks"][0]["rows"]}
    assert rows["B"] == "unknown"
