STORED = {"temperature:{}": "amaneq/xadc/{}/temperature", "rate:{}": "amaneq/channels/{}/rate",
          "count:{}": "amaneq/channels/{}/count"}
UNITS = {"amaneq/xadc/{}/temperature": "℃", "amaneq/channels/{}/rate": "Hz"}


def readings(monitors):
    data = monitors.get("amaneq") or {}
    found = {}
    for target, values in (data.get("xadc") or {}).items():
        found[f"temperature:{target}"] = (f"FPGA 温度 {target}", "℃", values.get("temperature"))
    for channel in data.get("channels") or []:
        number = channel["channel"]
        found[f"rate:{number}"] = (f"レート ch {number}", "Hz", channel.get("rate"))
        found[f"count:{number}"] = (f"カウント ch {number}", "", channel.get("count"))
    return found
