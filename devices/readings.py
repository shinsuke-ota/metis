"""Numbers of a device by name, for calculated values and for graphs.

A plugin takes part by adding devices/<name>/readings.py with ``readings(monitors)``, a pure function
that returns ``{key: (label, unit, value)}`` from the monitor values the plugin already publishes.
A key is a name, optionally followed by arguments: ``rate:3`` is written ``rate('NODE:ID', 3)`` in a
formula. A value that cannot be told now is None; a device that cannot be read returns no keys.
"""
import importlib
import importlib.util
import logging
import math
import re
from functools import lru_cache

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
