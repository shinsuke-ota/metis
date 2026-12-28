"""AMANEQ on the summary page: one card with a row per board."""
from devices.summary import DEFAULTS, card, checks, device_cell, number, number_field, row, table

ORDER = 20


def options(devices):
    return [checks("columns", "表示する項目", [("hbf", "HBF"), ("temperature", "FPGA 温度"), ("rate", "レート")]),
            *(number_field(f"channel:{d['id']}", f"{d['name']} のレートを出す ch", "空欄は最大の ch", 127)
              for d in devices)]


def busiest(data):
    """The unmasked channel with the highest rate."""
    masked = set(data.get("masked_channels") or [])
    rates = [(c["rate"], c["channel"]) for c in data.get("channels") or []
             if isinstance(c.get("rate"), (int, float)) and c["channel"] not in masked]
    if not rates:
        return "—"
    rate, channel = max(rates)
    return f"{number(rate)} /s (ch {channel})"


def rate_of(data, channel):
    """The rate of a chosen channel, even when it is masked."""
    rate = next((c.get("rate") for c in data.get("channels") or [] if c["channel"] == channel), None)
    return f"{number(rate)} /s (ch {channel})"


def board(device, channel=None):
    data = device["monitors"].get("amaneq") or {}
    hbf = data.get("hbf_state")
    temperature = ((data.get("xadc") or {}).get("base") or {}).get("temperature")
    return row([device["name"], device_cell(device), "—" if hbf is None else "ON" if hbf else "OFF",
                number(temperature, 1, "℃"),
                busiest(data) if channel is None else rate_of(data, channel)], device, link=True)


def cards(devices, chosen=DEFAULTS):
    # "最大" only when every rate shown is one.
    picked = any(chosen.number(f"channel:{d['id']}") is not None for d in devices)
    return [card("AMANEQ", devices, [
        table(["ボード", "状態", ("hbf", "HBF"), ("temperature", ">FPGA 温度"),
               ("rate", ">レート" if picked else ">最大レート")],
              [board(d, chosen.number(f"channel:{d['id']}")) for d in devices], chosen.hidden("columns"))])]


def problems(device):
    data = device["monitors"].get("amaneq") or {}
    if not data.get("host"):
        return [("host", "unknown", "接続先が設定されていません")]
    if data.get("error"):
        return [("offline", "unknown", f"読み出せません：{data['error']}")]
    job = data.get("initialization") or {}
    if job.get("state") == "failed":
        return [("job", "warning", f"初期化に失敗：{job.get('error') or '機器の画面で確認してください'}")]
    if job.get("state") in ("queued", "running"):
        return [("job", "warning", "初期化の実行中")]
    return []
