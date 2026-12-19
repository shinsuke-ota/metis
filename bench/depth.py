"""E3: relay depth.  leaf -> R1 -> ... -> Rd -> sink, all real nodes.

Reports monitor latency (leaf tick to sink), operation round trip from the
top relay, and what happens to slow operations under the fixed 5 s timeout.
The leaf runs a ``sleeper`` test plugin (a counter with extra ``sleep`` and
``block`` operations) installed only in a temporary copy of the repository.

    python -m bench.depth --depths 0 1 2 4 8
"""
import argparse
import asyncio
import json
import shutil
import tempfile
import time
from pathlib import Path

import httpx

from bench.harness import REPO, NodeProcess, Sink, percentile

SLEEPER = '''
import asyncio
import time
from devices.base import BaseDevice
from devices.counter.plugin import CounterDevice


class SleeperDevice(CounterDevice):
    def __init__(self):
        super().__init__()
        BaseDevice.__init__(self, __file__)

    async def operate(self, name, parameters):
        if name == "sleep":
            await asyncio.sleep(float(parameters["seconds"]))
            return {"slept": parameters["seconds"]}
        if name == "block":
            time.sleep(float(parameters["seconds"]))
            return {"blocked": parameters["seconds"]}
        if name == "echo":
            return {"echo": True}
        return await super().operate(name, parameters)


def create_device():
    return SleeperDevice()
'''


def make_copy():
    root = Path(tempfile.mkdtemp(prefix="metis-copy-")) / "metis"
    shutil.copytree(REPO, root, ignore=shutil.ignore_patterns("node_modules", ".git", "run", "bench"))
    plugin = root / "devices" / "sleeper"
    (plugin / "dist").mkdir(parents=True)
    (plugin / "__init__.py").write_text("")
    (plugin / "plugin.py").write_text(SLEEPER)
    manifest = json.loads((root / "devices/counter/manifest.json").read_text())
    manifest["plugin_id"] = "sleeper"
    (plugin / "manifest.json").write_text(json.dumps(manifest))
    shutil.copy(root / "devices/counter/dist" / manifest["entry"], plugin / "dist" / manifest["entry"])
    return root


async def op(client, node, device, name, parameters, timeout=30):
    t0 = time.perf_counter()
    response = await client.post(f"{node.http}/api/devices/{device}/operations",
                                 json={"operation": name, "parameters": parameters}, timeout=timeout)
    return response.status_code, time.perf_counter() - t0, response.text[:120]


async def build_chain(leaf, relays, sink, instances):
    leaf.start()
    for relay in relays:
        relay.start()
    await asyncio.gather(*(n.wait_ready() for n in [leaf, *relays]))
    top = relays[-1] if relays else leaf
    # configure top-down so every parent exists before its child connects
    chain = [leaf, *relays]
    for i in range(len(chain) - 1, -1, -1):
        node = chain[i]
        parent = sink.url if i == len(chain) - 1 else chain[i + 1].children_url
        if i == 0:
            await node.configure("L", parent, "sleeper", instances)
        else:
            await node.configure(f"R{i}", parent)
    return leaf, relays, top


async def measure(copy, depth, port, window, instances, timeout_matrix):
    tmp = tempfile.mkdtemp(prefix="metis-e3-")
    sink = await Sink(port + 50).start()
    names = [f"s{i}" for i in range(instances)]
    leaf = NodeProcess(port, f"{tmp}/L", copy)
    relays = [NodeProcess(port + 1 + i, f"{tmp}/R{i + 1}", copy) for i in range(depth)]
    t_config = time.time()
    try:
        leaf, relays, top = await build_chain(leaf, relays, sink, names)
        target = f"L:{names[0]}"
        visible = await sink.wait_for(lambda: target in sink.latest_catalog(), 30, 0.01)
        t_visible = time.time() - t_config
        await asyncio.sleep(2)
        sink.reset()
        await asyncio.sleep(window)
        lat = list(sink.latencies)
        result = {"depth": depth, "hops_to_sink": depth + 1, "visible": visible,
                  "startup_visible_s": round(t_visible, 2),
                  "monitor_lat_p50_ms": round(percentile(lat, 50) * 1e3, 2),
                  "monitor_lat_p99_ms": round(percentile(lat, 99) * 1e3, 2),
                  "monitor_samples": len(lat)}
        async with httpx.AsyncClient() as client:
            rtts = []
            for _ in range(100):
                code, elapsed, _ = await op(client, top, target, "echo", {})
                if code == 200:
                    rtts.append(elapsed)
            result["op_ok"] = len(rtts)
            result["op_rtt_p50_ms"] = round(percentile(rtts, 50) * 1e3, 2)
            result["op_rtt_p99_ms"] = round(percentile(rtts, 99) * 1e3, 2)
            if timeout_matrix:
                matrix = {}
                for seconds in (3.0, 4.5, 4.9, 5.2):
                    code, elapsed, text = await op(client, top, target, "sleep", {"seconds": seconds})
                    matrix[str(seconds)] = {"status": code, "elapsed_s": round(elapsed, 2), "body": text[:60]}
                result["sleep_ops"] = matrix
                # a synchronous plugin call blocks the leaf's event loop
                sink.reset()
                sink.keep_samples = True
                await asyncio.sleep(2)
                start = time.time()
                block = asyncio.create_task(op(client, top, target, "block", {"seconds": 3}))
                await asyncio.sleep(0.5)
                echo = await op(client, leaf, target, "echo", {})
                code, elapsed, _ = await block
                await asyncio.sleep(2)
                arrivals = sorted(a for a, device, metric, *_ in sink.samples if metric == "count" and device == target)
                gaps = [b - a for a, b in zip(arrivals, arrivals[1:])]
                result["block_3s"] = {"status": code, "elapsed_s": round(elapsed, 2),
                                      "echo_on_leaf_during_block_s": round(echo[1], 2),
                                      "max_monitor_gap_s": round(max(gaps), 2) if gaps else None}
        return result
    finally:
        for node in [leaf, *relays]:
            node.kill()
        await sink.stop()
        shutil.rmtree(tmp, ignore_errors=True)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--depths", type=int, nargs="+", default=[0, 1, 2, 4, 8])
    parser.add_argument("--instances", type=int, default=10)
    parser.add_argument("--window", type=float, default=10)
    parser.add_argument("--timeouts", action="store_true")
    parser.add_argument("--port", type=int, default=18300)
    args = parser.parse_args()
    copy = make_copy()
    try:
        for depth in args.depths:
            result = await measure(copy, depth, args.port, args.window, args.instances, args.timeouts)
            print(json.dumps(result, ensure_ascii=False), flush=True)
    finally:
        shutil.rmtree(copy.parent, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
