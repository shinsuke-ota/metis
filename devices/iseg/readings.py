from .summary import quantity

ITEMS = (("voltage", "測定電圧", "Status.voltageMeasure", "V"), ("current", "測定電流", "Status.currentMeasure", "A"),
         ("set_voltage", "設定電圧", "Control.voltageSet", "V"))
ONLINE = "iseg/online"
STORED = {f"{key}:{{}}/{{}}/{{}}": (f"iseg/modules/{{}}:{{}}/channels/{{}}/{item}",
                                 lambda values, unit=unit: quantity({"item": values}, "item", unit))
          for key, _, item, unit in ITEMS}


def readings(monitors):
    """Channels are named line/module address/channel, e.g. voltage:0/1/3."""
    data = monitors.get("iseg") or {}
    found = {}
    for module in (data.get("modules") or []) if data.get("online") else []:
        serial = str(module.get("Status.serialNumber") or "")
        for channel, items in module["channels"].items():
            address = f"{module.get('line')}/{module.get('address')}/{channel}"
            policy = (data.get("policies") or {}).get(f"{serial}:{channel}") or {}
            name = policy.get("label") or address
            for key, label, item, unit in ITEMS:
                found[f"{key}:{address}"] = (f"{name} {label}", unit, quantity(items, item, unit))
    return found
