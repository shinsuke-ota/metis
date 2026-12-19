"""E1: how many monitor messages per second one relay node can forward.

A real node X sits between fake children (synthetic load) and a sink (fake
parent).  For each offered load we report what reached the sink, the
latency from generation to arrival, the CPU of X and how long X needed to
drain its backlog after the load stopped.

    python -m bench.throughput --children 10 --devices 10 20 50 --rate 1 10
"""
import argparse
import asyncio
import json
import multiprocessing as mp
import shutil
import tempfile
import time

from bench.harness import NodeProcess, Sink, close_all, fake_children, percentile


def generator(url, children, devices, rate, duration, queue):
    async def run():
        ready = asyncio.Event()
        connections, sent = await fake_children(url, children, devices, rate, duration, ready=ready)
        queue.put(("done", sent, time.time()))
        await asyncio.sleep(30)  # keep children connected while X drains
        await close_all(connections)
    asyncio.run(run())


async def watch(url, counter):
    import httpx
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("GET", url) as response:
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    counter[0] += 1


async def measure(children, devices, rate, warmup, window, port, managers=None, sse=0):
    tmp = tempfile.mkdtemp(prefix="metis-e1-")
    sink = await Sink(port + 1).start()
    node = NodeProcess(port, f"{tmp}/X").start()
    try:
        await node.wait_ready()
        await node.configure("X", sink.url, managers=managers)
        await sink.wait_for(lambda: sink.catalogs, 10)
        queue = mp.Queue()
        proc = mp.Process(target=generator, args=(node.children_url, children, devices, rate,
                                                  warmup + window + 2, queue))
        t_start = time.time()
        proc.start()
        total = children * devices
        ok = await sink.wait_for(lambda: len(sink.latest_catalog()) >= total, 300, 0.05)
        catalog_ready_s = time.time() - t_start
        events = [0]
        watchers = [asyncio.create_task(watch(
            f"{node.http}/api/devices/F{i % children}:d{(i // children) % devices}/monitors/count/events", events))
            for i in range(sse)]
        await asyncio.sleep(warmup)
        setup_catalogs = [size for _, size, _ in sink.catalogs]
        sink.reset()
        cpu = node.cpu()
        cpu.cpu_percent()
        t0 = time.time()
        await asyncio.sleep(window)
        elapsed = time.time() - t0
        cpu_window = cpu.cpu_percent()
        sse_events = events[0]
        for task in watchers:
            task.cancel()
        delivered = sink.monitor_count
        latencies = list(sink.latencies)
        mbytes = sink.monitor_bytes
        # Drain: wait until nothing more arrives for 1 s after the generator stops.
        while True:
            try:
                _, sent, gen_end = queue.get_nowait()
                break
            except Exception:
                await asyncio.sleep(0.05)
        last = sink.monitor_count
        while True:
            await asyncio.sleep(1)
            if sink.monitor_count == last:
                break
            last = sink.monitor_count
        drain = max(0.0, (sink.last or gen_end) - gen_end)
        tail_lat = sink.latencies[-200:] if sink.latencies else []
        proc.terminate()
        proc.join()
        result = {
            "children": children, "devices_per_child": devices, "devices": total,
            "rate_per_device": rate, "offered_per_s": total * rate,
            "catalog_ok": ok, "sent_total": sent,
            "delivered_per_s": round(delivered / elapsed, 1),
            "monitor_kB_per_s": round(mbytes / elapsed / 1024, 1),
            "lat_p50_ms": round(percentile(latencies, 50) * 1e3, 2),
            "lat_p99_ms": round(percentile(latencies, 99) * 1e3, 2),
            "lat_max_ms": round(max(latencies) * 1e3, 1) if latencies else None,
            "lat_end_ms": round(percentile(tail_lat, 50) * 1e3, 1),
            "cpu_pct": round(cpu_window, 1),
            "sse_clients": sse, "sse_events_per_s": round(sse_events / elapsed, 1),
            "rss_MB": round(cpu.memory_info().rss / 2**20, 1),
            "drain_s": round(drain, 2),
            "catalog_ready_s": round(catalog_ready_s, 2),
            "catalog_msgs_setup": len(setup_catalogs),
            "catalog_MB_last": round(setup_catalogs[-1] / 2**20, 2) if setup_catalogs else None,
            "catalog_MB_total": round(sum(setup_catalogs) / 2**20, 1),
            "catalog_msgs_window": len(sink.catalogs),
        }
        return result
    finally:
        node.kill()
        await sink.stop()
        shutil.rmtree(tmp, ignore_errors=True)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--children", type=int, nargs="+", default=[10])
    parser.add_argument("--devices", type=int, nargs="+", default=[10])
    parser.add_argument("--rate", type=float, nargs="+", default=[1])
    parser.add_argument("--warmup", type=float, default=3)
    parser.add_argument("--window", type=float, default=10)
    parser.add_argument("--port", type=int, default=18100)
    parser.add_argument("--sse", type=int, nargs="+", default=[0],
                        help="screens watching one device's monitor each (SSE clients on X)")
    parser.add_argument("--summary", action="store_true",
                        help="give X a counter_summary management plugin (observes the catalog)")
    args = parser.parse_args()
    managers = {"summary": "counter_summary"} if args.summary else None
    for children in args.children:
        for devices in args.devices:
            for rate in args.rate:
                for sse in args.sse:
                    result = await measure(children, devices, rate, args.warmup, args.window, args.port,
                                           managers, sse)
                    result["summary_plugin"] = args.summary
                    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
