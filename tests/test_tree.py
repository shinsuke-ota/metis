"""End-to-end tests: real nodes in subprocesses plus fake peers over WebSocket."""
import asyncio
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import websockets

import protocol

ROOT = Path(__file__).resolve().parent.parent


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http(method, url, body=None, timeout=15):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read() or "null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or "null")


def wait_for(predicate, timeout=15, interval=0.1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise AssertionError("condition not met in time")


class NodeProcess:
    def __init__(self, tmp_path, name):
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.ws = f"ws://127.0.0.1:{self.port}/ws/children"
        self.log = open(tmp_path / f"{name}.log", "w")
        self.process = subprocess.Popen(
            [sys.executable, "serve.py", "--port", str(self.port), "--data-dir", str(tmp_path / name)],
            cwd=ROOT, stdout=self.log, stderr=subprocess.STDOUT)
        wait_for(self.ready)

    def ready(self):
        try:
            return http("GET", self.url + "/api/config", timeout=1)[0] == 200
        except OSError:
            return False

    def configure(self, **values):
        status, body = http("PUT", self.url + "/api/config", values)
        assert status == 200, body
        return body

    def states(self):
        return http("GET", self.url + "/api/states")[1]

    def devices(self):
        return {device["id"]: device for device in http("GET", self.url + "/api/devices")[1]}

    def stop(self):
        self.process.terminate()
        self.process.wait(10)
        self.log.close()


@pytest.fixture
def nodes(tmp_path):
    started = []

    def start(name, **config):
        node = NodeProcess(tmp_path, name)
        started.append(node)
        if config.get("device_plugin"):
            config.setdefault("device_instances", [config["device_plugin"]])
        if config:
            node.configure(**config)
        return node

    yield start
    for node in started:
        node.stop()


def test_chain_replicates_catalog_and_routes_operations(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    d = nodes("D", node_id="D", parent_ws=b.ws, device_plugin="counter")
    device = wait_for(lambda: a.devices().get("D:counter"))
    assert device["connected"]
    assert wait_for(lambda: a.states()["topology"]["subtree"] == ["A", "B", "D"])
    assert d.states()["topology"]["ancestors"] == ["A", "B"]
    assert b.states()["topology"]["children"]["D"]["protocol_version"] == protocol.PROTOCOL_VERSION
    # A state change travels upward as a diff and is applied at the root.
    status, _ = http("POST", a.url + "/api/devices/D:counter/operations",
                     {"operation": "set_rate", "parameters": {"rate": 0}})
    assert status == 200
    assert wait_for(lambda: a.devices()["D:counter"]["state"] == "critical")
    status, _ = http("POST", a.url + "/api/devices/D:counter/operations",
                     {"operation": "set_rate", "parameters": {"rate": 5}})
    assert wait_for(lambda: a.devices()["D:counter"]["state"] == "healthy")


def test_duplicate_node_id_in_another_branch_is_refused(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    nodes("X1", node_id="X", parent_ws=b.ws, device_plugin="counter")
    wait_for(lambda: "X" in a.states()["topology"]["subtree"])
    # Directly under the root: refused at hello.
    x2 = nodes("X2", node_id="X", parent_ws=a.ws)
    error = wait_for(lambda: x2.states()["topology"]["upstream_error"])
    assert error["code"] == protocol.CLOSE_DUPLICATE
    # Under another intermediate node: E accepts it, A refuses the ID and E drops it.
    e = nodes("E", node_id="E", parent_ws=a.ws)
    wait_for(lambda: "E" in a.states()["topology"]["subtree"])
    x3 = nodes("X3", node_id="X", parent_ws=e.ws, device_plugin="clock")
    error = wait_for(lambda: x3.states()["topology"]["upstream_error"])
    assert error["code"] == protocol.CLOSE_DUPLICATE
    assert wait_for(lambda: "X" not in e.states()["topology"]["children"])
    assert any(c["kind"] == "duplicate" and c["node_ids"] == ["X"] for c in a.states()["topology"]["conflicts"])
    assert "X:clock" not in a.devices() and a.devices()["X:counter"]["connected"]


def test_duplicate_of_an_ancestor_is_refused(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    wait_for(lambda: b.states()["topology"]["ancestors"] == ["A"])
    fake = nodes("A2", node_id="A", parent_ws=b.ws)
    error = wait_for(lambda: fake.states()["topology"]["upstream_error"])
    assert error["code"] == protocol.CLOSE_LOOP
    assert "B" in a.states()["topology"]["subtree"]  # the branch itself stays connected


def test_loop_is_refused(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    wait_for(lambda: a.states()["topology"]["subtree"] == ["A", "B"])
    a.configure(node_id="A", parent_ws=b.ws)  # A -> B -> A
    error = wait_for(lambda: a.states()["topology"]["upstream_error"])
    assert error["code"] == protocol.CLOSE_LOOP
    assert b.states()["topology"]["ancestors"] == ["A"]


def run(coroutine):
    return asyncio.run(asyncio.wait_for(coroutine, 30))


def test_request_timeout_is_configurable_and_forwarded(nodes):
    a = nodes("A", node_id="A", request_timeout="2")
    entry = {"id": "S:dev", "connected": True, "state": "healthy",
             "plugin": {"entry": "dev.js", "revision": "r"}, "assets": {"dev.js": ""}, "monitors": {}}

    async def scenario():
        async with websockets.connect(a.ws) as ws:
            await ws.send(protocol.encode("hello", node_id="S", subtree=["S"]))
            welcome = json.loads(await ws.recv())
            assert welcome["type"] == "welcome" and welcome["path"] == ["A"]
            await ws.send(protocol.encode("catalog", devices={"S:dev": entry}, seq=1))
            await asyncio.to_thread(wait_for, lambda: "S:dev" in a.devices())
            started = time.monotonic()
            status, body = await asyncio.to_thread(
                http, "POST", a.url + "/api/devices/S:dev/operations",
                {"operation": "x", "parameters": {}, "timeout": 0.5})
            elapsed = time.monotonic() - started
            assert status == 504 and "0.5" in body["detail"]
            assert elapsed < 1.5
            request = json.loads(await ws.recv())
            assert request["type"] == "request" and 0 < request["timeout"] < 0.5
            started = time.monotonic()
            status, _ = await asyncio.to_thread(
                http, "POST", a.url + "/api/devices/S:dev/operations", {"operation": "x"})
            assert status == 504 and 1.8 < time.monotonic() - started < 3.5
            request = json.loads(await ws.recv())
            assert 1.5 < request["timeout"] < 2
            # Disconnecting fails a pending request at once instead of after the timeout.
            call = asyncio.create_task(asyncio.to_thread(
                http, "POST", a.url + "/api/devices/S:dev/operations",
                {"operation": "x", "timeout": 20}))
            await ws.recv()
            started = time.monotonic()
        status, body = await call
        assert status == 503 and "disconnected" in body["detail"]
        assert time.monotonic() - started < 5
    run(scenario())


def test_v1_child_and_malformed_messages(nodes):
    a = nodes("A", node_id="A")
    entry = {"id": "L:dev", "connected": True, "state": "healthy",
             "plugin": {"entry": "dev.js", "revision": "r"}, "assets": {"dev.js": ""}, "monitors": {}}

    async def scenario():
        async with websockets.connect(a.ws) as ws:
            await ws.send(json.dumps({"type": "hello", "node_id": "L"}))  # version 1
            await ws.send("not json")
            await ws.send(json.dumps({"type": "catalog", "devices": {"L:dev": entry, "L:bad": {"x": 1}}}))
            devices = await asyncio.to_thread(wait_for, lambda: a.devices() or None)
            assert "L:dev" in devices and "L:bad" not in devices
            call = asyncio.create_task(asyncio.to_thread(
                http, "POST", a.url + "/api/devices/L:dev/operations", {"operation": "x"}))
            request = json.loads(await ws.recv())  # no welcome for a version-1 child
            assert request["type"] == "request" and "v" not in request and "timeout" not in request
            await ws.send(json.dumps({"type": "reply", "request_id": request["request_id"], "value": 42}))
            assert await call == (200, 42)
    run(scenario())


def test_child_sends_diffs_and_resyncs(nodes):
    port = free_port()
    received = []

    async def scenario():
        resynced = asyncio.Event()

        async def parent(ws):
            hello = json.loads(await ws.recv())
            assert hello["v"] == protocol.PROTOCOL_VERSION and hello["subtree"] == ["D"]
            await ws.send(protocol.encode("welcome", node_id="P", path=["P"], features=list(protocol.FEATURES)))
            async for raw in ws:
                message = json.loads(raw)
                received.append(message)
                if message["type"] == "catalog_delta" and not resynced.is_set():
                    resynced.set()
                    await ws.send(protocol.encode("catalog_resync"))

        async with websockets.serve(parent, "127.0.0.1", port):
            d = nodes("D", node_id="D", parent_ws=f"ws://127.0.0.1:{port}/ws/children",
                      device_plugin="counter")
            await asyncio.to_thread(wait_for, lambda: d.states()["topology"]["ancestors"] == ["P"])
            await asyncio.to_thread(http, "POST", d.url + "/api/devices/D:counter/operations",
                                    {"operation": "set_rate", "parameters": {"rate": 0}})
            await asyncio.wait_for(resynced.wait(), 10)
            await asyncio.to_thread(wait_for, lambda: sum(m["type"] == "catalog" for m in received) >= 2)
    run(scenario())
    catalogs = [m for m in received if m["type"] in ("catalog", "catalog_delta")]
    assert catalogs[0]["type"] == "catalog" and "D:counter" in catalogs[0]["devices"]
    delta = next(m for m in catalogs if m["type"] == "catalog_delta")
    assert delta["seq"] == catalogs[0]["seq"] + 1
    assert delta["patch"]["D:counter"]["state"] == "critical"
    assert "assets" not in delta["patch"]["D:counter"] and not delta["upsert"]
    assert any(m["type"] == "topology" and m["subtree"] == ["D"] for m in received)
    assert catalogs[-1]["type"] == "catalog"  # full copy after catalog_resync


def test_moving_a_node_to_another_parent_is_not_a_conflict(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    c = nodes("C", node_id="C", parent_ws=a.ws, device_plugin="counter")
    wait_for(lambda: a.states()["topology"]["subtree"] == ["A", "B", "C"])
    c.configure(node_id="C", parent_ws=b.ws, device_plugin="counter", device_instances=["counter"])
    wait_for(lambda: b.states()["topology"]["subtree"] == ["B", "C"])
    assert wait_for(lambda: a.devices()["C:counter"]["connected"])
    states = a.states()
    assert states["topology"]["conflicts"] == [] and c.states()["topology"]["upstream_error"] is None
    assert states["children"]["C"]["reconnected_via"] == "B"


def test_child_falls_back_to_v1_with_an_old_parent(nodes):
    port = free_port()
    received = []

    async def scenario():
        async def parent(ws):  # a parent that predates versioning
            async for raw in ws:
                received.append(json.loads(raw))

        async with websockets.serve(parent, "127.0.0.1", port):
            d = nodes("D", node_id="D", parent_ws=f"ws://127.0.0.1:{port}/ws/children",
                      device_plugin="counter")
            await asyncio.to_thread(wait_for, lambda: any(m["type"] == "catalog" for m in received))
            await asyncio.to_thread(http, "POST", d.url + "/api/devices/D:counter/operations",
                                    {"operation": "set_rate", "parameters": {"rate": 0}})
            await asyncio.to_thread(wait_for, lambda: sum(m["type"] == "catalog" for m in received) >= 2)
    run(scenario())
    assert received[0]["type"] == "hello"
    later = received[1:]
    assert all("v" not in m and m["type"] in protocol.V1_TYPES for m in later)
    assert not any(m["type"] == "catalog_delta" for m in later)


def test_timeout_behind_an_intermediate_node_is_reported_as_timeout(nodes):
    a = nodes("A", node_id="A")
    b = nodes("B", node_id="B", parent_ws=a.ws)
    entry = {"id": "S:dev", "connected": True, "state": "healthy",
             "plugin": {"entry": "dev.js", "revision": "r"}, "assets": {"dev.js": ""}, "monitors": {}}

    async def scenario():
        async with websockets.connect(b.ws) as ws:  # a device node that never answers
            await ws.send(protocol.encode("hello", node_id="S", subtree=["S"]))
            await ws.recv()
            await ws.send(protocol.encode("catalog", devices={"S:dev": entry}, seq=1))
            await asyncio.to_thread(wait_for, lambda: "S:dev" in a.devices())
            status, body = await asyncio.to_thread(
                http, "POST", a.url + "/api/devices/S:dev/operations", {"operation": "x", "timeout": 1})
            assert status == 504, body
    run(scenario())
