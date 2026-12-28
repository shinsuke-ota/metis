"""AMANEQ on the summary page: one card with a row per board."""
from devices.summary import card, device_cell, number, row, table

ORDER = 20


def busiest(data):
    """The unmasked channel with the highest rate."""
    masked = set(data.get("masked_channels") or [])
    rates = [(c["rate"], c["channel"]) for c in data.get("channels") or []
             if isinstance(c.get("rate"), (int, float)) and c["channel"] not in masked]
    if not rates:
        return "—"
    rate, channel = max(rates)
    return f"{number(rate)} /s (ch {channel})"


def board(device):
    data = device["monitors"].get("amaneq") or {}
    hbf = data.get("hbf_state")
    temperature = ((data.get("xadc") or {}).get("base") or {}).get("temperature")
    return row([device["name"], device_cell(device), "—" if hbf is None else "ON" if hbf else "OFF",
                number(temperature, 1, "℃"), busiest(data)], device, link=True)


def cards(devices):
    return [card("AMANEQ", devices, [
        table(["ボード", "状態", "HBF", ">FPGA 温度", ">最大レート"], [board(d) for d in devices])])]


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
