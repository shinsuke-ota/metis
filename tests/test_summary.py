"""Summary page: plugin cards from sample monitor values, and problems on a real node tree."""
import json

import devices.amaneq.summary as amaneq
import devices.iseg.summary as iseg
import devices.nestdaq.summary as nestdaq
import devices.process.summary as process
import devices.rph034.summary as rph034
import summary_layout
import summary_page
from devices.registry import PLUGINS
from devices.summary import Options
from summary_layout import CardLayout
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
        assert not hasattr(module, "problems") or isinstance(list(module.problems(fresh)), list)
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
    broken = [device("n:a", {"amaneq": {"channels": 5}}, plugin="amaneq")]
    cards = Summary().cards([CardLayout(source="amaneq")], broken, {}, {})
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


def test_card_options():
    boards = [device(f"n:a{i}", {"amaneq": {"channels": [{"channel": 0, "rate": 5.0}, {"channel": 1, "rate": 9.0}]}})
              for i in range(2)]
    card, = amaneq.cards(boards, Options({"channel:n:a0": 0, "columns": ["hbf", "temperature"]}))
    assert [c["label"] for c in card["blocks"][0]["columns"]] == ["ボード", "状態", "レート"]
    assert [row[-1] for row in cells(card)] == ["5 /s (ch 0)", "9 /s (ch 1)"]
    hv = [device("n:hv", iseg_monitors(2))]
    assert [c["value"] for c in iseg.options(hv)[1]["choices"]] == ["", "MWDC"]
    card, = iseg.cards(hv, Options({"groups": [""], "items": ["set"]}))
    assert [(t["title"], t["notes"]) for t in card["blocks"][0]["items"]] == [("X1", ["0.42 µA"])]
    rph = [device("n:r", {"rph034": {"channels": [{"channel": n, "label": "", "voltage": n} for n in (1, 2)]}})]
    card, = rph034.cards(rph, Options({"channels": ["n:r/1"], "columns": ["set", "current"]}))
    assert [row[:3] for row in cells(card)] == [["n:r", "CH 2", "2"]]
    daq, = nestdaq.cards([device("n:d", nestdaq_monitors())], Options({"services": ["S"], "facts": ["auto", "elapsed"]}))
    assert cells(daq, 1) == [] and [i["label"] for i in daq["blocks"][0]["items"]] == ["ラン番号", "状態"]


def test_vertical_limits_of_a_graph(nodes):  # noqa: F811
    limits = lambda **typed: Options({f"{end}:Hz": value for end, value in typed.items()}).limits("Hz")
    assert limits() == (None, None) and limits(max="1e3") == (None, 1000) and limits(min="-0.5", max="2") == (-0.5, 2)
    assert limits(min="5", max="5") == limits(max="nan") == limits(max="x") == limits(max=["1"]) == (None, None)

    node = nodes("A", node_id="A", device_plugin="counter", device_instances=["c1"])
    card = {"source": "graph", "options": {"series": ["A:c1/rate", "A:c1/count"], "max:Hz": "2.5", "max:V": "1"}}
    shown = http("POST", node.url + "/api/summary/preview", {"cards": [card]})[1]
    assert shown["cards"][0]["blocks"][0]["limits"] == {"Hz": [None, 2.5]}  # only of units that are drawn
    assert [f["key"] for f in shown["fields"][0] if f["type"] == "limits"] == ["Hz", ""]
    page = {"id": "all", "name": "全体", "cards": [card]}
    assert http("PUT", node.url + "/api/summary/layout", {"revision": 0, "pages": [page]})[0] == 200
    assert http("GET", node.url + "/api/summary")[1]["cards"][0]["blocks"][0]["limits"] == {"Hz": [None, 2.5]}


def test_every_plugin_declares_valid_options():
    for name, module in summary_page.MODULES.items():
        fresh = device(f"n:{name}", PLUGINS[name]().monitors(), "unknown", plugin=name)
        for field in module.options([fresh]):
            assert field["type"] in ("checks", "number", "select") and field["key"] and field["label"]


def test_pages_are_saved_shared_and_guarded(nodes):  # noqa: F811
    node = nodes("A", node_id="A", device_plugin="counter", device_instances=["c1", "c2"])
    layout = lambda: http("GET", node.url + "/api/summary/layout")[1]
    put = lambda body: http("PUT", node.url + "/api/summary/layout", body)
    first = layout()
    assert first == {"revision": 0, "pages": [{"id": "all", "name": "全体", "cards": None}]}
    preview = http("POST", node.url + "/api/summary/preview", {"cards": None})[1]
    assert [item["source"] for item in preview["layout"]] == ["counter", "nodes"]
    card = {"source": "counter", "devices": ["A:c2", "B:gone"], "title": "左", "width": 3, "options": {}}
    pages = [*first["pages"], {"id": "daq", "name": "DAQ", "cards": [card]}]
    assert put({"revision": 0, "pages": pages})[0] == 200
    assert put({"revision": 0, "pages": first["pages"]})[0] == 409  # someone else saved meanwhile
    assert len(layout()["pages"]) == 2
    shown = http("GET", node.url + "/api/summary?page=daq")[1]
    drawn, = shown["cards"]
    assert (drawn["title"], drawn["width"], [row[0] for row in cells(drawn)]) == ("左", 3, ["c2"])
    assert "B:gone" in drawn["blocks"][-1]["text"]
    assert shown["total"] == 2  # counts cover devices without a card
    assert http("GET", node.url + "/api/summary?page=none")[0] == 404
    for wrong in ([], [pages[0], pages[0]], [{"id": "あ", "name": "x"}], [{"id": "x", "name": " "}]):
        assert put({"revision": 1, "pages": wrong})[0] == 422
    log = http("GET", node.url + "/api/operation-log")[1]
    assert [entry["operation"] for entry in log].count("save_summary_layout") == 1


def test_layout_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "n.sqlite3"))
    page = summary_layout.PageLayout(id="hv", name="HV", cards=[CardLayout(source="iseg", options={"groups": ["X"]})])
    saved = summary_layout.save(summary_layout.Layout(pages=[page]), summary_layout.load())
    assert saved.revision == 1 and summary_layout.load() == saved
