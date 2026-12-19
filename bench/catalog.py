"""E2: catalog size, propagation of a single state change, and the size limit.

fake children -> X (real relay) -> Y (real relay) -> sink

For each device count we report the catalog size, how long the first full
catalog took to reach the sink, and how long one device's state change took
to reach the sink (X and Y resend the whole catalog for it).

    python -m bench.catalog --devices 100 1000 5000 --asset-kb 3
"""
import argparse
import asyncio
import json
import shutil
import tempfile
import time

import websockets

from bench.harness import NodeProcess, Sink, counter_plugin_entry


async def measure(total, children, asset_kb, port):
    tmp = tempfile.mkdtemp(prefix="metis-e2-")
    sink = await Sink(port + 2).start()
    y = NodeProcess(port + 1, f"{tmp}/Y").start()
    x = NodeProcess(port, f"{tmp}/X").start()
    connections = []
    try:
        await asyncio.gather(x.wait_ready(), y.wait_ready())
        await y.configure("Y", sink.url)
        await x.configure("X", y.children_url)
        await sink.wait_for(lambda: "X" in json.dumps(sink.other) or sink.catalogs, 10)
        await asyncio.sleep(2.5)  # let X connect to Y
        per_child = total // children
        catalogs = []
        for index in range(children):
            child_id = f"F{index}"
            catalog = {}
            for d in range(per_child):
                entry = counter_plugin_entry(f"{child_id}:d{d}")
                if asset_kb:
                    name = entry["plugin"]["entry"]
                    entry["assets"][name] = entry["assets"][name].ljust(int(asset_kb * 1024), " ")
                catalog[entry["id"]] = entry
            catalogs.append(catalog)
        t0 = time.time()
        for index, catalog in enumerate(catalogs):
            ws = await websockets.connect(x.children_url, max_size=None)
            await ws.send(json.dumps({"type": "hello", "node_id": f"F{index}"}))
            await ws.send(json.dumps({"type": "catalog", "devices": catalog}))
            connections.append(ws)
        full = await sink.wait_for(lambda: len(sink.latest_catalog()) >= total, 120, 0.02)
        t_full = time.time() - t0
        sizes = [size for _, size, _ in sink.catalogs]
        await asyncio.sleep(1)
        # One device changes state: the child resends its catalog.
        target = next(iter(catalogs[0]))
        catalogs[0][target]["state"] = "warning"
        before = len(sink.catalogs)
        t1 = time.time()
        await connections[0].send(json.dumps({"type": "catalog", "devices": catalogs[0]}))
        changed = await sink.wait_for(
            lambda: sink.latest_catalog().get(target, {}).get("state") == "warning", 60, 0.002)
        t_change = time.time() - t1
        await asyncio.sleep(0.5)
        y_log = (y.data_dir / "serve.log").read_text(errors="replace")
        x_log = (x.data_dir / "serve.log").read_text(errors="replace")
        return {
            "devices": total, "asset_kB": asset_kb or 3.3,
            "catalog_MB": round(max(sizes) / 2**20, 2) if sizes else None,
            "full_catalog_at_sink": full, "full_catalog_s": round(t_full, 2),
            "catalog_msgs_to_sink": len(sizes),
            "state_change_seen": changed, "state_change_ms": round(t_change * 1e3, 1) if changed else None,
            "catalog_msgs_for_change": len(sink.catalogs) - before,
            "x_connected_to_y": "1009" not in x_log and "too big" not in x_log.lower(),
            "x_log_tail": x_log.strip().splitlines()[-1][:160] if x_log.strip() else "",
            "y_log_tail": y_log.strip().splitlines()[-1][:160] if y_log.strip() else "",
            "rss_X_MB": round(x.cpu().memory_info().rss / 2**20), "rss_Y_MB": round(y.cpu().memory_info().rss / 2**20),
        }
    finally:
        for ws in connections:
            await ws.close()
        x.kill()
        y.kill()
        await sink.stop()
        shutil.rmtree(tmp, ignore_errors=True)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--devices", type=int, nargs="+", default=[100, 1000])
    parser.add_argument("--children", type=int, default=10)
    parser.add_argument("--asset-kb", type=float, default=0,
                        help="pad each device's screen asset to this size (0 = real counter.js)")
    parser.add_argument("--port", type=int, default=18200)
    args = parser.parse_args()
    for total in args.devices:
        print(json.dumps(await measure(total, args.children, args.asset_kb, args.port)), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
