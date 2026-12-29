from units import from_base

STORED = {"value:{}": ("values/items/{}", lambda values: from_base(values.get("value"), values.get("unit") or ""))}
UNITS = {"values/items/{}/value": "./unit", "values/items/{}/previous/value": "../unit",
         "values/items/{}/missing_seconds": "s"}


def readings(monitors):
    return {f"value:{item['id']}": (item["label"], item["unit"], item["value"])
            for item in (monitors.get("values") or {}).get("items") or []}
