"""Numbers of a device by name, for calculated values and for graphs.

A plugin takes part by adding devices/<name>/readings.py with ``readings(monitors)``, a pure function
that returns ``{key: (label, unit, value)}`` from the monitor values the plugin already publishes.
A key is a name, optionally followed by arguments: ``rate:3`` is written ``rate('NODE:ID', 3)`` in a
formula. A value that cannot be told now is None; a device that cannot be read returns no keys.

To show the past of its readings from the monitor history as well, the module says where they are:
``STORED = {"rate:{}": "amaneq/channels/{}/rate"}``, or ``(item, function)`` when the number has to be
worked out from ``{rest of the item's name: value}`` of what the history has at and below that item.
``ONLINE`` may name an item that is 0 while the values are old. Numbers in the history are in units
without a prefix, as ``UNITS`` of the module says (see units.py), and the function gives them back in
the unit of ``readings``.
"""
import importlib
import importlib.util
import logging
import math
import re
from functools import lru_cache
from typing import Callable, NamedTuple

from value_history import item_name, item_part

LOG = logging.getLogger(__name__)


class Unavailable(Exception):
    """Why there is no value now, in words for people."""


@lru_cache(maxsize=None)
def module(plugin):
    if not isinstance(plugin, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", plugin):
        return None
    try:
        if importlib.util.find_spec(f"devices.{plugin}.readings"):
            return importlib.import_module(f"devices.{plugin}.readings")
    except Exception:
        LOG.exception("Ignoring invalid readings module: %s", plugin)
    return None


def finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def device_readings(info):
    """{key: (label, unit, value)} of one entry of the node's catalog."""
    source = module((info.get("plugin") or {}).get("plugin_id"))
    if source is None:
        return {}
    try:
        found = source.readings(info.get("monitors") or {})
    except Exception:  # monitor values come from other nodes, possibly of another version
        LOG.debug("readings of %s failed", info.get("id"), exc_info=True)
        return {}
    return {key: (label, unit, value if finite(value) else None) for key, (label, unit, value) in found.items()}


class Readings:
    """The readings of every device at one moment; each device is worked out once, when asked for."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.cache = {}

    def of(self, device_id):
        if device_id not in self.cache:
            info = self.catalog.get(device_id)
            self.cache[device_id] = device_readings(info) if info else {}
        return self.cache[device_id]

    def value(self, device_id, key):
        info = self.catalog.get(device_id)
        if info is None:
            raise Unavailable(f"{device_id} が見つかりません")
        if not info.get("connected"):
            raise Unavailable(f"{device_id} との接続が切れています")
        found = self.of(device_id).get(key)
        if found is None:
            raise Unavailable(f"{device_id} に {key} がありません")
        if found[2] is None:
            raise Unavailable(f"{device_id} の {key} が読めていません")
        return found[2]


class Stored(NamedTuple):
    """Where the monitor history has a reading."""
    item: str
    number: Callable  # {rest of the item's name: value} -> number or None
    online: str | None


def fit(template, text, part="[^/]+?"):
    """The parts of text that stand in the {} of the template, or None."""
    found = re.fullmatch(f"({part})".join(map(re.escape, template.split("{}"))), text)
    return found and found.groups()


def templates():
    from devices.registry import PLUGINS  # which imports the plugins, and one of them this module
    for name in PLUGINS:
        source = module(name)
        for key, where in getattr(source, "STORED", {}).items():
            item, number = where if isinstance(where, tuple) else (where, lambda values: values.get(""))
            yield key, item, number, getattr(source, "ONLINE", None)


def unit_rules(item):
    """What the plugins say in UNITS about the unit of an item of the history, or None."""
    from devices.registry import PLUGINS
    for name in PLUGINS:
        for where, unit in getattr(module(name), "UNITS", {}).items():
            if fit(where, item) is not None:
                return unit
    return None


@lru_cache(maxsize=4096)
def stored(key):
    """Every place a reading may be. The device tells which: it may be away, and its plugin unknown."""
    return [Stored(item.format(*map(item_name, parts)), number, online)
            for template, item, number, online in templates() if (parts := fit(template, key, ".+?")) is not None]


def kind_of(key):
    return key.partition(":")[0]


@lru_cache(maxsize=4096)
def stored_key(item, kind):
    """The key of the reading of this kind ("rate") kept at the item, or at the entry whose value the item is."""
    for name in (item, item.removesuffix("/value")):
        for template, where, _, _ in templates():
            if kind_of(template) == kind and (parts := fit(where, name)) is not None:
                return template.format(*map(item_part, parts))
    return None


def channel_series(logical, part, key):
    """The series ID of a value by the name of its channel, which follows it from module to module.

    It has the kind of the reading as well, because several can be worked out from the same items.
    """
    return "/".join(["channel", item_name(logical), kind_of(key), *([part] if part else [])])


def sources(series, channels):
    """[(from, until, device ID, key)] a series is made of, in seconds; None is without limit.

    channels: what ChannelNames.channels has. Most series are one reading: "<device ID>/<key>".
    """
    device_id, _, key = series.partition("/")
    if device_id != "channel":
        return [(None, None, device_id, key)]
    logical, kind, part = [*key.split("/", 2), "", ""][:3]
    found = []
    for start, end, device_id, item in channels.get(item_part(logical), []):
        key = stored_key(f"{item}/{part}" if part else item, kind)
        if key:
            found.append((start, end, device_id, key))
    return found


def channel_readings(readings, channels):
    """[(channel, part, device ID, key)] of what the channels stand for now."""
    found = []
    for logical, periods in channels.items():
        _, end, device_id, item = periods[-1]
        for key in readings.of(device_id) if end is None else ():
            for where in dict.fromkeys(place.item for place in stored(key)):
                if where == item or where + "/value" == item:
                    found.append((logical, "", device_id, key))
                elif where.startswith(item + "/") and stored_key(where, kind_of(key)) == key:
                    found.append((logical, where[len(item) + 1:], device_id, key))
    return found
