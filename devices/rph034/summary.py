"""RPH-034 high voltage on the summary page: one card with a row per channel."""
from devices.summary import DEFAULTS, card, checks, device_cell, number, row, table, text

ORDER = 40


def channels(device):
    return (device["monitors"].get("rph034") or {}).get("channels") or []


def label(channel):
    return channel.get("label") or f"CH {channel['channel']}"


def options(devices):
    return [checks("columns", "表示する項目", [("set", "設定電圧"), ("voltage", "測定電圧"), ("current", "測定電流")]),
            checks("channels", "チャンネル", [(f"{d['id']}/{c['channel']}", f"{d['name']} {label(c)}")
                                         for d in devices for c in channels(d)])]


def cards(devices, chosen=DEFAULTS):
    rows = []
    for device in devices:
        shown = [c for c in channels(device) if f"{device['id']}/{c['channel']}" not in chosen.hidden("channels")]
        for channel in shown:
            first = channel is shown[0]
            rows.append(row([device["name"] if first else "", label(channel),
                             number(channel.get("set_voltage")), number(channel.get("voltage")),
                             number(channel.get("current")), device_cell(device) if first else ""],
                            device, link=first))
    return [card("高電圧 RPH-034", devices, [
        table(["機器", "チャンネル", ("set", ">設定電圧"), ("voltage", ">測定電圧"),
               ("current", ">測定電流"), "状態"], rows, chosen.hidden("columns")),
        text("電圧と電流は機器の生値です")])]


def problems(device):
    data = device["monitors"].get("rph034") or {}
    if not data.get("host"):
        return [("host", "unknown", "接続先が設定されていません")]
    return [("offline", "unknown", data.get("error") or "まだ読み出せていません")]
