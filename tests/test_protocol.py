"""Unit tests for the versioned message schemas and catalog diffs."""
import json

import pytest

import protocol
from protocol import ProtocolError


def entry(state="healthy", revision="r1", monitors=None):
    return {"id": "D:clock", "connected": True, "state": state,
            "plugin": {"entry": "clock.js", "revision": revision},
            "assets": {"clock.js": "x" * 1000}, "monitors": monitors or {}, "samples": []}


def test_v1_messages_without_version_are_accepted():
    message = protocol.decode(json.dumps({"type": "hello", "node_id": "D"}))
    assert message["node_id"] == "D"
    assert protocol.decode('{"type":"catalog","devices":{}}')["devices"] == {}


@pytest.mark.parametrize("raw", [
    "not json", "[]", '{"type":"nope","v":2}', '{"type":"hello","v":2}',
    '{"type":"hello","v":2,"node_id":""}', '{"type":"hello","v":0,"node_id":"D"}',
    '{"type":"request","v":2,"request_id":"r","device_id":"D:x","operation":"o","timeout":"5"}',
    '{"type":"topology","subtree":["A"]}',  # version-2 type without v
    '{"type":"catalog_delta","v":2,"seq":-1}',
    '{"type":[],"v":2}', '{"type":{},"v":2}', '{"type":null}',
])
def test_invalid_messages_are_rejected(raw):
    with pytest.raises(ProtocolError):
        protocol.decode(raw)


def test_unknown_fields_are_kept_for_forward_compatibility():
    message = protocol.decode('{"type":"state","v":2,"value":{},"extra":1}')
    assert message["extra"] == 1


def test_messages_for_v1_peers_drop_v2_fields():
    request = protocol.message("request", 1, request_id="r", device_id="D:x", operation="o",
                               parameters={}, timeout=3)
    assert "v" not in request and "timeout" not in request
    reply = protocol.message("reply", 1, request_id="r", error="late", error_kind="timeout")
    assert reply == {"type": "reply", "request_id": "r", "error": "late"}
    hello = protocol.message("hello", 1, node_id="D", subtree=["D"])
    assert hello == {"type": "hello", "node_id": "D"}
    with pytest.raises(ProtocolError):
        protocol.message("topology", 1, subtree=["D"])
    assert protocol.message("topology", 2, subtree=["D"])["v"] == 2


def test_negotiation_picks_the_common_version():
    assert protocol.negotiate(1) == 1
    assert protocol.negotiate(2) == 2
    assert protocol.negotiate(99) == protocol.PROTOCOL_VERSION
    assert protocol.negotiate(0) is None
    assert protocol.negotiate("2") is None


def test_catalog_diff_sends_only_changed_fields():
    before = {"D:clock": entry()}
    after = {"D:clock": entry(state="warning", monitors={"time": 1}),
             "E:clock": {**entry(), "id": "E:clock"}}
    upsert, patch, remove = protocol.catalog_diff(protocol.catalog_metadata(before), after)
    assert list(upsert) == ["E:clock"]
    assert patch == {"D:clock": {"state": "warning", "monitors": {"time": 1}, "samples": []}}
    assert "assets" not in patch["D:clock"]
    assert remove == []
    _, _, remove = protocol.catalog_diff(protocol.catalog_metadata(after), before)
    assert remove == ["E:clock"]


def test_monitor_only_changes_produce_no_diff():
    before = protocol.catalog_metadata({"D:clock": entry()})
    assert protocol.catalog_diff(before, {"D:clock": entry(monitors={"time": 2})}) == ({}, {}, [])


def test_catalog_entry_validation():
    assert protocol.valid_catalog_entry(entry())
    assert not protocol.valid_catalog_entry({**entry(), "connected": "yes"})
    assert not protocol.valid_catalog_entry({**entry(), "plugin": {"entry": "x"}})
    assert not protocol.valid_catalog_entry(None)
