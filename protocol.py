"""Versioned message schemas for the node-to-node WebSocket protocol.

Every message is a JSON object with a ``type`` and a protocol version ``v``.
Messages without ``v`` come from nodes that predate versioning and are
treated as version 1.  A child announces the highest version it speaks in
``hello``; a parent that understands versions answers with ``welcome`` and the
negotiated version.  A parent that predates versioning sends no ``welcome``,
so the child keeps speaking version 1 (full catalogs, no topology messages).

Version history
  1  hello, catalog (full), monitor, state, request, reply  (no ``v`` field)
  2  ``v`` on every message, welcome, topology, ancestry, conflict,
     catalog_delta, catalog_resync, request ``timeout``, reply ``error_kind``
     (``timeout`` keeps a downstream timeout distinct from a lost connection)

Within version 2, optional parts are announced as ``features`` in hello and welcome:
  read_times  ``read_at`` in monitor messages and catalog entries, and the message read_times, which
              says that values were read again and are the same. ``read_at`` is {group of items: ms since
              the epoch} as stamped by the node that has the device; other nodes pass it on unchanged.
"""
import json
from numbers import Real

PROTOCOL_VERSION = 2
MIN_PROTOCOL_VERSION = 1

# Close codes sent by a parent when it refuses a child (4000–4999 are private).
CLOSE_INCOMPATIBLE = 4001   # no common protocol version
CLOSE_DUPLICATE = 4002      # node ID already used elsewhere in the tree
CLOSE_LOOP = 4003           # connecting would create a cycle
CLOSE_INVALID_HELLO = 1008  # policy violation, as before versioning

FEATURE_CATALOG_DELTA = "catalog_delta"
FEATURE_TOPOLOGY = "topology"
FEATURE_READ_TIMES = "read_times"
FEATURES = (FEATURE_CATALOG_DELTA, FEATURE_TOPOLOGY, FEATURE_READ_TIMES)

NODE_ID_PATTERN = r"[A-Za-z0-9_-]{1,100}"


class ProtocolError(ValueError):
    """A message that cannot be parsed or does not match its schema."""


def _string_list(value):
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value)


def _number(value):
    return isinstance(value, Real) and not isinstance(value, bool)


def _non_negative_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _times(value):
    return isinstance(value, dict) and all(_non_negative_int(at) and at < 2**53 for at in value.values())


def _kinds(value):
    return isinstance(value, dict) and all(isinstance(kind, str) for kind in value.values())


def _dict(value):
    return isinstance(value, dict)


def _string(value):
    return isinstance(value, str)


def _non_empty_string(value):
    return isinstance(value, str) and bool(value)


def _any(value):
    return True


# type -> (required fields, optional fields); each maps a field to a check.
SCHEMAS = {
    "hello": ({"node_id": _non_empty_string},
              {"subtree": _string_list, "features": _string_list}),
    "welcome": ({"node_id": _non_empty_string},
                {"path": _string_list, "features": _string_list}),
    "catalog": ({"devices": _dict}, {"seq": _non_negative_int}),
    "catalog_delta": ({"seq": _non_negative_int},
                      {"upsert": _dict, "patch": _dict, "remove": _string_list}),
    "catalog_resync": ({}, {}),
    "topology": ({"subtree": _string_list}, {}),
    "ancestry": ({"path": _string_list}, {}),
    "conflict": ({"node_ids": _string_list}, {"reason": _string}),
    "monitor": ({"device_id": _non_empty_string, "monitors": _dict},
                {"samples": list, "read_at": _times}),
    "read_times": ({"device_id": _non_empty_string, "read_at": _times}, {}),
    "state": ({"value": _dict}, {}),
    "request": ({"request_id": _non_empty_string, "device_id": _non_empty_string,
                 "operation": _string},
                {"parameters": _dict, "timeout": _number}),
    "reply": ({"request_id": _non_empty_string},
              {"value": _any, "error": _string, "error_kind": _string}),
}

# The only message types a version-1 peer understands.
V1_TYPES = {"hello", "catalog", "monitor", "state", "request", "reply"}


def _check_type(value, check):
    return isinstance(value, check) if isinstance(check, type) else check(value)


def validate(message):
    """Check a decoded message against its schema and return it.

    Unknown types are rejected so callers can log and ignore them; unknown
    fields are kept, which lets newer minor revisions add optional fields.
    """
    if not isinstance(message, dict):
        raise ProtocolError("message must be a JSON object")
    kind = message.get("type")
    if not isinstance(kind, str) or kind not in SCHEMAS:
        raise ProtocolError(f"unknown message type {kind!r}")
    version = message.get("v", 1)
    if not _non_negative_int(version) or not MIN_PROTOCOL_VERSION <= version:
        raise ProtocolError(f"invalid protocol version {version!r}")
    if version == 1 and kind not in V1_TYPES:
        raise ProtocolError(f"{kind} requires protocol version 2")
    required, optional = SCHEMAS[kind]
    for field, check in required.items():
        if field not in message:
            raise ProtocolError(f"{kind}: missing field {field!r}")
        if not _check_type(message[field], check):
            raise ProtocolError(f"{kind}: invalid field {field!r}")
    for field, check in optional.items():
        if field in message and not _check_type(message[field], check):
            raise ProtocolError(f"{kind}: invalid field {field!r}")
    return message


def decode(raw):
    """Parse one WebSocket text frame into a validated message."""
    try:
        message = json.loads(raw)
    except (TypeError, ValueError) as error:
        raise ProtocolError(f"invalid JSON: {error}") from None
    return validate(message)


def message(kind, version=PROTOCOL_VERSION, **fields):
    """Build a message for a peer that speaks ``version``.

    Version-1 peers never receive ``v`` or the fields added in version 2.
    """
    if version < 2:
        if kind not in V1_TYPES:
            raise ProtocolError(f"{kind} cannot be sent to a version-1 peer")
        fields.pop("timeout", None)
        fields.pop("error_kind", None)
        if kind == "hello":
            fields = {"node_id": fields["node_id"]}
        if kind == "catalog":
            fields.pop("seq", None)
        return {"type": kind, **fields}
    return {"type": kind, "v": version, **fields}


def encode(kind, version=PROTOCOL_VERSION, **fields):
    return json.dumps(message(kind, version, **fields))


def negotiate(peer_version):
    """Return the version to use with a peer announcing ``peer_version``, or None."""
    if not _non_negative_int(peer_version) or peer_version < MIN_PROTOCOL_VERSION:
        return None
    return min(peer_version, PROTOCOL_VERSION)


def valid_catalog_entry(info):
    """Entries are dereferenced by catalog(), /api/devices and /plugins."""
    if not isinstance(info, dict) or not isinstance(info.get("connected"), bool):
        return False
    plugin = info.get("plugin")
    assets = info.get("assets")
    return (isinstance(plugin, dict) and isinstance(plugin.get("entry"), str)
            and isinstance(plugin.get("revision"), str) and isinstance(assets, dict)
            and _kinds(info.get("history_kinds", {}))
            and isinstance(info.get("monitors", {}), dict) and _times(info.get("read_at", {})))


# Fields that change with every monitor update and travel in ``monitor``
# messages instead of catalog diffs.
VOLATILE_FIELDS = ("monitors", "read_at", "samples")  # samples: only sent by older nodes, and not used


def catalog_metadata(catalog):
    return {key: {name: value for name, value in info.items() if name not in VOLATILE_FIELDS}
            for key, info in catalog.items()}


def catalog_diff(previous, current):
    """Compute (upsert, patch, remove) between two catalog metadata snapshots.

    ``previous`` is metadata (without volatile fields) as last sent;
    ``current`` is the full catalog.  New entries are sent whole, changed
    entries only with their changed top-level fields plus the current
    monitor values, so a state change does not resend the plugin's
    JavaScript assets.
    """
    upsert, patch = {}, {}
    for key, info in current.items():
        meta = {name: value for name, value in info.items() if name not in VOLATILE_FIELDS}
        before = previous.get(key)
        if before is None or before.keys() != meta.keys():
            upsert[key] = info
            continue
        changed = {name: value for name, value in meta.items() if before[name] != value}
        if changed:
            # Carry the latest values too, e.g. when a device reconnects.
            changed.update((name, info[name]) for name in VOLATILE_FIELDS if name in info)
            patch[key] = changed
    remove = [key for key in previous if key not in current]
    return upsert, patch, remove
