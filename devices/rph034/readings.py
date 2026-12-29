STORED = {f"{key}:{{}}": f"rph034/channels/{{}}/{key}" for key in ("voltage", "current", "set_voltage")}


def readings(monitors):
    """Voltages and currents are the raw values of the device, so they have no unit."""
    found = {}
    for channel in (monitors.get("rph034") or {}).get("channels") or []:
        name = channel.get("label") or f"CH {channel['channel']}"
        for key, label in (("voltage", "測定電圧"), ("current", "測定電流"), ("set_voltage", "設定電圧")):
            found[f"{key}:{channel['channel']}"] = (f"{name} {label}（生値）", "", channel.get(key))
    return found
