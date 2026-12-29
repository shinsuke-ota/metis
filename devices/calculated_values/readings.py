STORED = {"value:{}": "values/items/{}/value"}


def readings(monitors):
    return {f"value:{item['id']}": (item["label"], item["unit"], item["value"])
            for item in (monitors.get("values") or {}).get("items") or []}
