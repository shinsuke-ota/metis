"""Shared helpers for the METIS load and recovery benchmarks.

Everything runs on one host: real nodes are started as ``serve.py`` processes,
a *sink* plays the parent of the topmost node and timestamps what arrives, and
*fake children* connect to a node's ``/ws/children`` to offer synthetic load.
"""
import asyncio
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
import psutil
import websockets

REPO = Path(__file__).resolve().parent.parent
COUNTER_DIR = REPO / "devices" / "counter"


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="microseconds")


def iso_to_epoch(value):
    return datetime.fromisoformat(value).timestamp()


def percentile(values, q):
    if not values:
        return float("nan")
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(q / 100 * (len(ordered) - 1))))
    return ordered[index]


class NodeProcess:
    """One real METIS node started with serve.py."""

    def __init__(self, port, data_dir, repo=REPO):
        self.port = port
        self.data_dir = Path(data_dir)
        self.repo = Path(repo)
        self.proc = None
        self.log = None

    @property
    def http(self):
        return f"http://127.0.0.1:{self.port}"

    @property
    def children_url(self):
        return f"ws://127.0.0.1:{self.port}/ws/children"

    def start(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log = open(self.data_dir / "serve.log", "ab")
        self.proc = subprocess.Popen(
            [sys.executable, "serve.py", "--port", str(self.port), "--data-dir", str(self.data_dir),
             "--shutdown-timeout", "1"],
            cwd=self.repo, stdout=self.log, stderr=subprocess.STDOUT)
        return self

    async def wait_ready(self, timeout=20):
        deadline = time.monotonic() + timeout
        async with httpx.AsyncClient() as client:
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"node on {self.port} exited; see {self.data_dir}/serve.log")
                try:
                    if (await client.get(self.http + "/api/config", timeout=1)).status_code == 200:
                        return
                except httpx.HTTPError:
                    pass
                await asyncio.sleep(0.05)
        raise TimeoutError(f"node on {self.port} did not start")

    async def configure(self, node_id, parent_ws="", plugin="", instances=None, managers=None):
        body = {"node_id": node_id, "parent_ws": parent_ws, "device_plugin": plugin,
                "device_instances": instances or [], "management_plugins": managers or {}}
        async with httpx.AsyncClient() as client:
            response = await client.put(self.http + "/api/config", json=body, timeout=10)
            if response.status_code != 200:
                raise RuntimeError(f"configure {node_id} on {self.port}: {response.status_code} {response.text}")

    def cpu(self):
        return psutil.Process(self.proc.pid)

    def kill(self, sig=signal.SIGKILL):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(sig)
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.log:
            self.log.close()
            self.log = None


class Sink:
    """A fake parent that records every message from the node below it."""

    def __init__(self, port):
        self.port = port
        self.server = None
        self.connections = 0
        self.connected_at = []
        self.reset()

    def reset(self):
        self.monitor_count = 0
        self.monitor_bytes = 0
        self.latencies = []
        self.catalogs = []  # (arrival, bytes, devices dict)
        self.other = {}
        self.first = None
        self.last = None
        self.samples = []  # (arrival, device_id, metric, value, acquired_at)
        self.keep_samples = False

    @property
    def url(self):
        return f"ws://127.0.0.1:{self.port}/ws/children"

    async def handler(self, ws):
        self.connections += 1
        self.connected_at.append(time.time())
        self.ws = ws
        try:
            await self._consume(ws)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            # like a real parent: the child's devices are no longer reachable
            self.catalogs.append((time.time(), 0, {}))

    async def _consume(self, ws):
        async for raw in ws:
            arrival = time.time()
            message = json.loads(raw)
            kind = message.get("type")
            if kind == "monitor":
                self.monitor_count += 1
                self.monitor_bytes += len(raw)
                self.first = self.first or arrival
                self.last = arrival
                for sample in message.get("samples") or []:
                    try:
                        acquired = iso_to_epoch(sample["acquired_at"])
                    except (KeyError, ValueError, TypeError):
                        continue
                    if sample.get("metric") in ("count", "seq"):
                        self.latencies.append(arrival - acquired)
                    if self.keep_samples:
                        self.samples.append((arrival, message.get("device_id"), sample.get("metric"),
                                             sample.get("value"), acquired))
            elif kind == "catalog":
                self.catalogs.append((arrival, len(raw), message.get("devices", {})))
            else:
                self.other[kind] = self.other.get(kind, 0) + 1

    async def start(self):
        self.server = await websockets.serve(self.handler, "127.0.0.1", self.port, max_size=None)
        return self

    async def stop(self):
        self.server.close()
        await self.server.wait_closed()

    def latest_catalog(self):
        return self.catalogs[-1][2] if self.catalogs else {}

    async def wait_for(self, predicate, timeout, step=0.005):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            await asyncio.sleep(step)
        return False


def counter_plugin_entry(device_id):
    manifest = json.loads((COUNTER_DIR / "manifest.json").read_text())
    asset = (COUNTER_DIR / "dist" / manifest["entry"]).read_text()
    import hashlib
    manifest["revision"] = hashlib.sha256(asset.encode()).hexdigest()
    return {"id": device_id, "connected": True, "plugin": manifest, "assets": {manifest["entry"]: asset},
            "monitors": {"count": {"count": 0, "rate": 1.0}}, "samples": [], "state": "healthy"}


def fake_monitor(device_id, seq):
    stamp = now_iso()
    return json.dumps({"type": "monitor", "device_id": device_id,
                       "monitors": {"count": {"count": seq, "rate": 1.0}},
                       "samples": [{"namespace": "bench", "source_key": device_id, "metric": "seq",
                                    "unit": "1", "value": seq, "acquired_at": stamp,
                                    "time_source": "node"}]})


async def fake_children(url, children, devices, rate, duration, prefix="F", ready=None):
    """Offer ``children`` fake child nodes with ``devices`` each, every device
    changing ``rate`` times per second, for ``duration`` seconds.
    Returns the number of monitor messages actually sent."""
    sent = 0
    connections = []
    for index in range(children):
        child_id = f"{prefix}{index}"
        ws = await websockets.connect(url, max_size=None)
        await ws.send(json.dumps({"type": "hello", "node_id": child_id}))
        await ws.send(json.dumps({"type": "state", "value": {"state": "healthy", "reason": "bench"}}))
        catalog = {f"{child_id}:d{d}": counter_plugin_entry(f"{child_id}:d{d}") for d in range(devices)}
        await ws.send(json.dumps({"type": "catalog", "devices": catalog}))
        connections.append((ws, list(catalog)))
    if ready:
        ready.set()
    if rate <= 0 or duration <= 0:
        return connections, 0
    tick = 0.05
    start = time.monotonic()
    seq = 0
    owed = 0.0
    total_rate = rate * children * devices
    ids = [(ws, device_id) for ws, devices_ in connections for device_id in devices_]
    cursor = 0
    while time.monotonic() - start < duration:
        owed += total_rate * tick
        batch = int(owed)
        owed -= batch
        for _ in range(batch):
            ws, device_id = ids[cursor % len(ids)]
            cursor += 1
            seq += 1
            await ws.send(fake_monitor(device_id, seq))
            sent += 1
        target = start + (tick * (1 + (time.monotonic() - start) // tick))
        await asyncio.sleep(max(0, target - time.monotonic()))
    return connections, sent


async def close_all(connections):
    for ws, _ in connections:
        await ws.close()
