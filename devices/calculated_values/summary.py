"""Calculated values on the summary page: a tile each, with its recent past."""
from devices.summary import DEFAULTS, SPANS, card, checks, graph, select, state_cell

ORDER = 5


def items(device):
    return (device["monitors"].get("values") or {}).get("items") or []


def options(devices):
    return [checks("values", "表示する値", [(f"{d['id']}/{i['id']}", i["label"]) for d in devices for i in items(d)]),
            checks("parts", "表示する項目", [("graph", "時間変化のグラフ")]), select("span", "グラフの期間", SPANS)]


def duration(seconds):
    return f"{seconds} 秒" if seconds < 120 else f"{seconds // 60} 分" if seconds < 7200 else f"{seconds // 3600} 時間"


def notes(item):
    found = [item["error"]] if item["error"] else []
    if item["integral"]:
        if not item["counting"] and not item["error"]:
            found.append("積算は停止中")
        if item["missing_seconds"]:
            found.append(f"欠測 {duration(item['missing_seconds'])}")
        if item["previous"]:
            found.append(f"前回 {item['previous']['text']}")
    return found


def tile(device, item, chosen):
    known = device["connected"] and item["value"] is not None
    value, _, unit = item["text"].partition(" ")
    return {"title": item["label"], "status": None if known else state_cell("unknown"), "stale": not known,
            "value": value, "unit": unit, "notes": notes(item),
            "graph": None if "graph" in chosen.hidden("parts") else graph(
                [(f"{device['id']}/value:{item['id']}", item["label"], item["unit"])], chosen.span())}


def cards(devices, chosen=DEFAULTS):
    tiles = [tile(d, i, chosen) for d in devices for i in items(d) if f"{d['id']}/{i['id']}" not in chosen.hidden("values")]
    return [card("計算値", devices, [{"type": "tiles", "items": tiles}] if tiles else [
        {"type": "text", "text": "計算値がまだ登録されていません"}], wide=True)]
