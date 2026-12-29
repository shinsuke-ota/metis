from devices.summary import total
from units import from_base

ONLINE = "nestdaq/online"


def number(values):
    try:
        return int(values.get(""))
    except (TypeError, ValueError):
        return None


def summed(key):
    return lambda values: from_base(total(value for name, value in values.items() if name.endswith(f"/{key}")), "MB/s")


STORED = {"running": ("nestdaq/summary", lambda values: int(values.get("") == "RUNNING")),
          "run_number": ("nestdaq/latest_run_number", number),
          "mb_in:{}": ("nestdaq/services/{}/instances", summed("mb_in")),
          "mb_out:{}": ("nestdaq/services/{}/instances", summed("mb_out"))}
UNITS = {f"nestdaq/services/{{}}/instances/{{}}/{key}": "MB/s" for key in ("mb_in", "mb_out")}


def readings(monitors):
    data = monitors.get("nestdaq") or {}
    if not data.get("online"):
        return {}
    try:
        run = int(data.get("latest_run_number"))
    except (TypeError, ValueError):
        run = None
    found = {"running": ("RUNNING（1 か 0）", "", int(data.get("summary") == "RUNNING")),
             "run_number": ("ラン番号", "", run)}
    for service in data.get("services") or []:
        for key, label in (("mb_in", "入力"), ("mb_out", "出力")):
            found[f"{key}:{service['service']}"] = (f"{service['service']} {label}", "MB/s",
                                                    total(i.get(key) for i in service["instances"]))
    return found
