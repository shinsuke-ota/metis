"""E6: sanity check with real leaf processes (counter instances) under one root.

    python -m bench.real_tree
"""
import asyncio, json, tempfile, time
from bench.harness import NodeProcess, Sink, percentile
async def main(leaves, inst):
    tmp = tempfile.mkdtemp()
    sink = await Sink(18609).start()
    root = NodeProcess(18600, f"{tmp}/root").start()
    ls = [NodeProcess(18610+i, f"{tmp}/L{i}").start() for i in range(leaves)]
    try:
        await asyncio.gather(*(n.wait_ready() for n in [root, *ls]))
        await root.configure("root", sink.url)
        for i, l in enumerate(ls):
            await l.configure(f"L{i}", root.children_url, "counter", [f"c{j}" for j in range(inst)])
        await sink.wait_for(lambda: len(sink.latest_catalog()) >= leaves*inst, 30)
        await asyncio.sleep(3); sink.reset(); c = root.cpu(); c.cpu_percent()
        lc = [l.cpu() for l in ls]; [x.cpu_percent() for x in lc]
        await asyncio.sleep(10)
        print(json.dumps({"real_leaves": leaves, "instances_each": inst, "devices": leaves*inst,
            "delivered_per_s": sink.monitor_count/10, "root_cpu_pct": c.cpu_percent(),
            "leaf_cpu_pct_mean": round(sum(x.cpu_percent() for x in lc)/leaves,1),
            "lat_p50_ms": round(percentile(sink.latencies,50)*1e3,2), "lat_p99_ms": round(percentile(sink.latencies,99)*1e3,2),
            "root_rss_MB": round(c.memory_info().rss/2**20), "leaf_rss_MB": round(lc[0].memory_info().rss/2**20)}))
    finally:
        for n in [root, *ls]: n.kill()
        await sink.stop()
for a in [(8,25),(20,10)]:
    asyncio.run(main(*a))
