STORED = {"rate": "count/rate", "count": "count/count"}


def readings(monitors):
    data = monitors.get("count") or {}
    return {"rate": ("レート", "Hz", data.get("rate")), "count": ("カウント", "", data.get("count"))}
