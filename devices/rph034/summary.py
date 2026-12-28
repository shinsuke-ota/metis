"""RPH-034 high voltage on the summary page: one card with a row per channel."""
from devices.summary import card, device_cell, number, row, table, text

ORDER = 40


def cards(devices):
    rows = []
    for device in devices:
        data = device["monitors"].get("rph034") or {}
        for channel in data.get("channels") or []:
            first = channel["channel"] == 1
            rows.append(row([device["name"] if first else "", channel.get("label") or f"CH {channel['channel']}",
                             number(channel.get("set_voltage")), number(channel.get("voltage")),
                             number(channel.get("current")), device_cell(device) if first else ""],
                            device, link=first))
    return [card("高電圧 RPH-034", devices, [
        table(["機器", "チャンネル", ">設定電圧", ">測定電圧", ">測定電流", "状態"], rows),
        text("電圧と電流は機器の生値です")])]


def problems(device):
    data = device["monitors"].get("rph034") or {}
    if not data.get("host"):
        return [("host", "unknown", "接続先が設定されていません")]
    return [("offline", "unknown", data.get("error") or "まだ読み出せていません")]
