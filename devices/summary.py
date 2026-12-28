"""Building blocks for the summary page (/summary).

A plugin takes part by adding devices/<name>/summary.py with any of:

* ``cards(devices)``: a list of cards for all connected or remembered devices of the plugin.
* ``problems(device)``: ``(key, state, text)`` tuples explaining a device that is not healthy.
* ``ORDER``: position of its cards on the page (default 100).

``devices`` are dicts with ``id``, ``name`` (short ID, for display), ``connected``, ``state`` and
``monitors``. The functions are pure: they run on the node that serves the page and only read the
monitor values the plugin already publishes. After a disconnection ``monitors`` still holds the last
received values. A plugin without this file is listed in a plain table.

Everything returned is JSON drawn by static/summary.js, which knows blocks but no plugins.
"""
import math

SEVERITY = {"critical": 0, "unknown": 1, "warning": 2, "healthy": 3, "undefined": 4}


def worst(states):
    """The same precedence as Node.device_status()."""
    return min(states, key=lambda state: SEVERITY.get(state, 1), default="undefined")


def number(value, digits=0, unit=""):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return "—"
    return f"{value:,.{digits}f}" + (f" {unit}" if unit else "")


def total(values):
    values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
    return sum(values) if values else None


def state_cell(state, text=None):
    """A cell with a status mark; text defaults to the name of the state."""
    return {"state": state, "text": text}


def device_cell(device):
    return state_cell(device["state"]) if device["connected"] else state_cell("unknown", "切断")


def card(title, devices, blocks, subtitle=None, wide=False):
    if subtitle is None:
        subtitle = devices[0]["id"] if len(devices) == 1 else f"{len(devices)} 台"
    return {"title": title, "subtitle": subtitle, "wide": wide, "blocks": blocks,
            "state": worst([device["state"] for device in devices]),
            "device_id": devices[0]["id"]}


def facts(*items):
    return {"type": "facts", "items": [item for item in items if item]}


def fact(label, value=None, size="normal", **clock):
    """clock: since=<unix time> counts up, until=<unix time> counts down."""
    return {"label": label, "value": value, "size": size, **clock}


def table(columns, rows):
    """columns: "name", or ">name" for right-aligned numbers. rows: from row()."""
    return {"type": "table", "rows": rows,
            "columns": [{"label": c.lstrip(">"), "right": c.startswith(">")} for c in columns]}


def row(cells, device=None, link=False):
    return {"cells": cells, "stale": bool(device and not device["connected"]),
            "device_id": device["id"] if device and link else None}


def text(value):
    return {"type": "text", "text": value}
