from units import from_base

ITEMS = (("voltage", "測定電圧", "V"), ("current", "測定電流", "µA"), ("set_voltage", "設定電圧", "V"))
STORED = {f"{key}:{{}}": (f"rph034/channels/{{}}/{key}", lambda values, unit=unit: from_base(values.get(""), unit))
          for key, _, unit in ITEMS}
UNITS = {f"rph034/channels/{{}}/{key}": unit
         for key, unit in (*((key, unit) for key, _, unit in ITEMS), ("current_limit", "µA"),
                             ("voltage_max", "V"), ("current_max", "µA"))}


def readings(monitors):
    found = {}
    for channel in (monitors.get("rph034") or {}).get("channels") or []:
        name = channel.get("label") or f"CH {channel['channel']}"
        for key, label, unit in ITEMS:
            found[f"{key}:{channel['channel']}"] = (f"{name} {label}", unit, channel.get(key))
    return found
