"""iseg high voltage on the summary page: a tile per channel, or a row per group for many channels."""
from devices.summary import DEFAULTS, card, checks, number, row, state_cell, table, text

from .plugin import read_quantity

ORDER = 30
MAX_TILES = 16


def flag(items, name):
    value = str((items.get(name) or {}).get("value")).lower()
    return True if value in ("1", "true") else False if value in ("0", "false") else None


def quantity(items, name, unit):
    item = items.get(name) or {}
    try:
        return read_quantity({"v": item.get("value"), "u": item.get("unit")}, unit)
    except (KeyError, TypeError, ValueError):
        return None


def volts(value):
    return number(value, 1)


def amperes(value):
    if value is None:
        return "—"
    return number(value * 1e3, 3, "mA") if abs(value) >= 1e-3 else number(value * 1e6, 2, "µA")


def channels(device):
    data = device["monitors"].get("iseg") or {}
    live = device["connected"] and data.get("online")
    found = []
    for module in data.get("modules") or []:
        serial = str(module.get("Status.serialNumber") or "")
        for channel, items in module["channels"].items():
            policy = (data.get("policies") or {}).get(f"{serial}:{channel}") or {}
            on = flag(items, "Status.on")
            if not live or on is None:
                state = state_cell("unknown", "不明")
            elif flag(items, "Error.currentTrip"):
                state = state_cell("warning", "トリップ")
            elif flag(items, "Status.voltageRamping"):
                state = state_cell("ramping", "ランプ中")
            else:
                state = state_cell("healthy", "ON") if on else state_cell("off", "OFF")
            found.append({"title": policy.get("label") or f"{module.get('line')}/{module.get('address')}/{channel}",
                          "group": policy.get("group") or "", "named": bool(policy.get("label") or policy.get("group")),
                          "on": on, "tripped": state["text"] == "トリップ", "status": state, "stale": not live,
                          "value": volts(quantity(items, "Status.voltageMeasure", "V")), "unit": "V",
                          "notes": [f"設定 {volts(quantity(items, 'Control.voltageSet', 'V'))} V",
                                    amperes(quantity(items, "Status.currentMeasure", "A"))]})
    # Unnamed channels that are off are usually unused: leave them to the device screen.
    used = [c for c in found if c["named"] or c["on"] or c["tripped"]]
    return used or found


def options(devices):
    groups = {c["group"] for d in devices for c in channels(d)}
    return [checks("items", "表示する項目", [("set", "設定電圧"), ("current", "電流")]),
            checks("groups", "グループ", [(name, name or "未分類") for name in sorted(groups)])]


def group_row(group, members):
    tripped = sum(c["tripped"] for c in members)
    states = {c["status"]["state"] for c in members}
    state = (state_cell("warning", f"トリップ {tripped}") if tripped else state_cell("unknown") if "unknown" in states
             else state_cell("ramping", "ランプ中") if "ramping" in states
             else state_cell("healthy") if any(c["on"] for c in members) else state_cell("off", "OFF"))
    return {**row([group or "未分類", state, f"{sum(bool(c['on']) for c in members)} / {len(members)}"]),
            "stale": members[0]["stale"]}


def cards(devices, chosen=DEFAULTS):
    notes = [i for i, key in enumerate(("set", "current")) if key not in chosen.hidden("items")]
    result = []
    for device in devices:
        found = [{**c, "notes": [c["notes"][i] for i in notes]} for c in channels(device)
                 if c["group"] not in chosen.hidden("groups")]
        shown, blocks = found, []
        if len(found) > MAX_TILES:
            groups = {}
            for channel in found:
                groups.setdefault(channel["group"], []).append(channel)
            blocks.append(table(["グループ", "状態", ">ON"], [group_row(g, m) for g, m in sorted(groups.items())]))
            shown = [c for c in found if c["tripped"]][:MAX_TILES]
        if shown:
            blocks.append({"type": "tiles", "items": shown})
        if not found:
            blocks.append(text("チャンネルの値がありません"))
        result.append(card("高電圧 iseg", [device], blocks, wide=True))
    return result


def problems(device):
    data = device["monitors"].get("iseg") or {}
    if not (data.get("connection") or {}).get("url"):
        return [("host", "unknown", "接続先が設定されていません")]
    if not data.get("online"):
        return [("offline", "unknown", f"読み出せません {data.get('error') or ''}".strip())]
    return [(f"trip:{c['title']}", "warning", f"{c['title']} がトリップ") for c in channels(device) if c["tripped"]]
