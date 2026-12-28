from devices.summary import total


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
