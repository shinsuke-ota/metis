"""Building blocks for the summary page (/summary).

A plugin takes part by adding devices/<name>/summary.py with any of:

* ``cards(devices, options)``: a list of cards for the given devices of the plugin.
* ``options(devices)``: fields the editor offers for such a card, from checks() and number_field().
* ``problems(device)``: ``(key, state, text)`` tuples explaining a device that is not healthy.
* ``ORDER``: position of its cards on the page (default 100).

``devices`` are dicts with ``id``, ``name`` (short ID, for display), ``connected``, ``state`` and
``monitors``. The functions are pure: they run on the node that serves the page and only read the
monitor values the plugin already publishes. After a disconnection ``monitors`` still holds the last
received values. A plugin without this file is listed in a plain table.

Everything returned is JSON drawn by static/summary.js, which knows blocks but no plugins.
"""
import math
import re

SEVERITY = {"critical": 0, "unknown": 1, "warning": 2, "healthy": 3, "undefined": 4}


def worst(states):
    """The same precedence as Node.device_status()."""
    return min(states, key=lambda state: SEVERITY.get(state, 1), default="undefined")


def number(value, digits=0, unit=""):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return "—"
    return f"{value:,.{digits}f}" + (f" {unit}" if unit else "")


def engineering(value, unit=""):
    """Four significant digits, with the prefix of a physical unit chosen by size: 12345 nA is 12.35 µA."""
    if number(value) == "—":
        return "—"
    match = re.fullmatch(r"([pnuµμmkMG]?)(A|C|V|W|Hz)", unit)
    if match and value:
        prefixes = "pnµm kMG"
        start = prefixes.index({"u": "µ", "μ": "µ", "": " "}.get(match[1], match[1]))
        size = min(len(prefixes) - 1, max(0, start + math.floor(math.log10(abs(value)) / 3 + 1e-12)))
        value, unit = value / 1000 ** (size - start), prefixes[size].strip() + match[2]
    digits = max(0, 3 - math.floor(math.log10(abs(value)))) if value else 0
    return number(value, min(digits, 6), unit)


class Options:
    """What the person who arranged the page chose for one card."""

    def __init__(self, values=None):
        self.values = values or {}

    def hidden(self, key):
        """Choices of a checks() field that were unticked. Storing these, rather than the ticked
        ones, makes channels and groups that appear later visible."""
        value = self.values.get(key)
        return set(value) if isinstance(value, list) else set()

    def number(self, key):
        value = self.values.get(key)
        return value if isinstance(value, int) else None

    def limits(self, unit):
        """(min, max) of the vertical axis of a unit; None is automatic. Kept as text, as typed."""
        low, high = (self.decimal(f"{end}:{unit}") for end in ("min", "max"))
        return (None, None) if None not in (low, high) and low >= high else (low, high)

    def decimal(self, key):
        try:
            value = float(self.values.get(key))
        except (TypeError, ValueError):
            return None
        return value if math.isfinite(value) else None

    def span(self):
        """Seconds that the graphs of the card cover."""
        value = self.number("span")
        return value if value in dict(SPANS) else SPANS[0][0]


DEFAULTS = Options()
SPANS = [(3600, "1 時間"), (600, "10 分"), (6 * 3600, "6 時間"), (86400, "24 時間"), (7 * 86400, "7 日")]


def checks(key, label, choices):
    """A list of tick boxes, all ticked at first. choices: (value, label) pairs."""
    return {"type": "checks", "key": key, "label": label,
            "choices": [{"value": value, "label": text} for value, text in choices]}


def select(key, label, choices):
    """One of the choices, the first unless another is picked. choices: (value, label) pairs."""
    return {"type": "select", "key": key, "label": label,
            "choices": [{"value": value, "label": text} for value, text in choices]}


def series_field(key, label):
    """A list of readings, picked from every device that has devices/<name>/readings.py."""
    return {"type": "series", "key": key, "label": label}


def number_field(key, label, placeholder, maximum):
    return {"type": "number", "key": key, "label": label, "placeholder": placeholder, "max": maximum}


def limits_field(unit, label):
    """The two ends of the vertical axis for a unit; see Options.limits()."""
    return {"type": "limits", "key": unit, "label": label}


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


def table(columns, rows, hidden=()):
    """columns: "name", or ">name" for right-aligned numbers. rows: from row().

    A column given as (key, name) is left out when hidden contains its key.
    """
    columns = [c if isinstance(c, tuple) else (None, c) for c in columns]
    keep = [i for i, (key, _) in enumerate(columns) if key is None or key not in hidden]
    return {"type": "table", "rows": [{**r, "cells": [r["cells"][i] for i in keep]} for r in rows],
            "columns": [{"label": columns[i][1].lstrip(">"), "right": columns[i][1].startswith(">")} for i in keep]}


def row(cells, device=None, link=False):
    return {"cells": cells, "stale": bool(device and not device["connected"]),
            "device_id": device["id"] if device and link else None}


def graph(series, span, limits=None):
    """A graph over time. series: (ID, label, unit) triples, where the ID is "<device ID>/<reading key>".

    Series with different units are drawn one below the other. The node records what a saved page
    shows; see Summary.recorded(). limits: {unit: (min, max)} of the vertical axes that are not automatic.
    """
    return {"type": "graph", "span": span, "limits": limits or {},
            "series": [{"id": name, "label": label, "unit": unit} for name, label, unit in series]}


def text(value):
    return {"type": "text", "text": value}
