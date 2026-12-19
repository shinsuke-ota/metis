"""E4: recovery after a relay or the parent stops.

sink <- A <- B <- D (counter), all real nodes.  For each scenario we report
how long the sink kept showing D as connected after the failure, how long
after the restart D was visible again, and how many counter samples never
reached the sink.

    python -m bench.recovery --outage 5
"""
import argparse
import asyncio
import json
import os
import shutil
import signal
import tempfile
import time

from bench.harness import NodeProcess, Sink

DEVICE = "D:c0"


def connected(sink):
    info = sink.latest_catalog().get(DEVICE)
    return bool(info and info.get("connected"))


def counts(sink, since, until):
    return sorted({value for arrival, device, metric, value, _ in sink.samples
                   if device == DEVICE and metric == "count" and since <= arrival <= until})


async def scenario(name, victim_key, how, outage, port):
    tmp = tempfile.mkdtemp(prefix="metis-e4-")
    sink = await Sink(port + 9).start()
    sink.keep_samples = True
    nodes = {"A": NodeProcess(port, f"{tmp}/A"), "B": NodeProcess(port + 1, f"{tmp}/B"),
             "D": NodeProcess(port + 2, f"{tmp}/D")}
    try:
        for node in nodes.values():
            node.start()
        await asyncio.gather(*(n.wait_ready() for n in nodes.values()))
        await nodes["A"].configure("A", sink.url)
        await nodes["B"].configure("B", nodes["A"].children_url)
        await nodes["D"].configure("D", nodes["B"].children_url, "counter", ["c0"])
        assert await sink.wait_for(lambda: connected(sink), 20)
        await asyncio.sleep(3)
        victim = nodes[victim_key]
        t_fail = time.time()
        if how == "kill":
            victim.kill(signal.SIGKILL)
        elif how == "term":
            victim.kill(signal.SIGTERM)
        elif how == "stop":
            os.kill(victim.proc.pid, signal.SIGSTOP)
        detected = await sink.wait_for(lambda: not connected(sink), 90 if how == "stop" else 30, 0.005)
        t_detect = time.time() - t_fail if detected else None
        remaining = outage - (time.time() - t_fail)
        if remaining > 0:
            await asyncio.sleep(remaining)
        t_restart = time.time()
        if how == "stop":
            os.kill(victim.proc.pid, signal.SIGCONT)
        else:
            victim.start()
        back = await sink.wait_for(lambda: connected(sink), 30, 0.005)
        t_back = time.time() - t_restart if back else None
        await asyncio.sleep(4)
        # samples: counter count rises by 1 each second at D
        seen = counts(sink, t_fail - 3, time.time())
        missing = [v for v in range(seen[0], seen[-1] + 1) if v not in seen] if seen else []
        # after a parent restart B's old reconnect delay applies; record connections at sink
        return {"scenario": name, "victim": victim_key, "signal": how, "outage_s": outage,
                "sink_sees_disconnect_s": round(t_detect, 2) if t_detect is not None else "not within limit",
                "visible_again_after_restart_s": round(t_back, 2) if t_back is not None else None,
                "missing_count_samples": len(missing),
                "sink_reconnections": sink.connections - 1}
    finally:
        for node in nodes.values():
            if node.proc and node.proc.poll() is None:
                with __import__("contextlib").suppress(ProcessLookupError):
                    os.kill(node.proc.pid, signal.SIGCONT)
            node.kill()
        await sink.stop()
        shutil.rmtree(tmp, ignore_errors=True)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--outage", type=float, default=5)
    parser.add_argument("--port", type=int, default=18400)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    cases = [("relay crash", "B", "kill"), ("relay graceful stop", "B", "term"),
             ("parent crash", "A", "kill"), ("relay hang (SIGSTOP)", "B", "stop")]
    for name, victim, how in cases:
        if args.only and how not in args.only:
            continue
        outage = max(args.outage, 60) if how == "stop" else args.outage
        print(json.dumps(await scenario(name, victim, how, outage, args.port), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
