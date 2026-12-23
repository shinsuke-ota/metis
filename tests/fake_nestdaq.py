"""A stand-in for NestDAQ processes, for tests and demonstrations without FairMQ.

It registers instances the way DaqServicePlugin does, follows ``change_state``
commands on the ``daqctl`` channel with a short delay per transition, and writes
MetricsPlugin-style hashes. Run it against a scratch Redis:

    python tests/fake_nestdaq.py --redis redis://127.0.0.1:6379 Sampler=2 Sink=1
"""
import argparse
import asyncio
import json
import random

import redis.asyncio as aioredis

# change_state command -> sequence of states it leads through, from any state before it.
ORDER = ["IDLE", "INITIALIZING DEVICE", "INITIALIZED", "BINDING", "BOUND", "CONNECTING", "DEVICE READY",
         "INITIALIZING TASK", "READY", "RUNNING"]
TARGET = {"CONNECT": "DEVICE READY", "INIT TASK": "READY", "RUN": "RUNNING"}


class Instance:
    def __init__(self, service, index):
        self.service, self.id = service, f"{service}-{index}"
        self.state = "IDLE"

    def key(self, name):
        return f"daq_service:{self.service}:{self.id}:{name}"


async def set_state(client, metrics, instance, state, ttl):
    instance.state = state
    await client.setex(instance.key("fair-mq-state"), ttl, state)
    await metrics.hset("metrics:state", instance.id, state)


async def transition(client, metrics, instance, command, delay, ttl):
    if command in TARGET:
        target = ORDER.index(TARGET[command])
        if instance.state not in ORDER:
            return
        for state in ORDER[ORDER.index(instance.state) + 1: target + 1]:
            await asyncio.sleep(delay)
            await set_state(client, metrics, instance, state, ttl)
    elif command == "STOP" and instance.state == "RUNNING":
        await asyncio.sleep(delay)
        await set_state(client, metrics, instance, "READY", ttl)
    elif command in ("RESET DEVICE", "RESET TASK"):
        await asyncio.sleep(delay)
        await set_state(client, metrics, instance, "IDLE" if command == "RESET DEVICE" else "DEVICE READY", ttl)
    elif command == "END":
        await asyncio.sleep(delay)
        await client.delete(instance.key("fair-mq-state"), instance.key("updatedTime"), instance.key("health"))
        instance.state = "GONE"


async def main(url, metrics_url, services, delay, ttl, stuck, vanish=frozenset()):
    client = aioredis.Redis.from_url(url, decode_responses=True)
    metrics = aioredis.Redis.from_url(metrics_url or url, decode_responses=True)
    instances = [Instance(service, index) for service, count in services for index in range(count)]
    for instance in instances:
        await set_state(client, metrics, instance, "IDLE", ttl)
        await client.hset(instance.key("health"), mapping={"hostName": "localhost", "hostIp": "127.0.0.1",
                                                            "uptime": "0", "serviceName": instance.service})
    pubsub = client.pubsub()
    await pubsub.subscribe("daqctl")

    async def heartbeat():
        while True:
            for instance in instances:
                if instance.state == "GONE":
                    continue
                await client.setex(instance.key("fair-mq-state"), ttl, instance.state)
                await client.setex(instance.key("updatedTime"), ttl, "2026-12-21 00:00:00")
                running = instance.state == "RUNNING"
                rate = random.uniform(900, 1100) if running else 0.0
                await metrics.hset("metrics:cpu-stat", instance.id, random.uniform(1, 5) + (40 if running else 0))
                await metrics.hset("metrics:ram-stat", instance.id, 120.0)
                await metrics.hset("metrics:num-msg", mapping={f"{instance.id}:data[0].out": rate,
                                                               f"{instance.id}:in[0].in": rate})
                await metrics.hset("metrics:mb", mapping={f"{instance.id}:data[0].out": rate / 1000,
                                                          f"{instance.id}:in[0].in": rate / 1000})
            await asyncio.sleep(1)

    beat = asyncio.create_task(heartbeat())
    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            command = json.loads(message["data"])
            if command.get("command") != "change_state":
                continue
            services_wanted, instances_wanted = command["services"], command["instances"]
            for instance in instances:
                if instance.id in stuck:
                    continue
                if instance.id in vanish:  # dies on its first command
                    asyncio.create_task(transition(client, metrics, instance, "END", delay, ttl))
                    continue
                if "all" in services_wanted or (instance.service in services_wanted and (
                        "all" in instances_wanted or f"{instance.service}:{instance.id}" in instances_wanted)):
                    asyncio.create_task(transition(client, metrics, instance, command["value"], delay, ttl))
    finally:
        beat.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--redis", default="redis://127.0.0.1:6379/0")
    parser.add_argument("--metrics", default="", help="metrics Redis (default: same as --redis)")
    parser.add_argument("--delay", type=float, default=0.05, help="seconds per state transition")
    parser.add_argument("--ttl", type=int, default=10)
    parser.add_argument("--stuck", action="append", default=[], help="instance id that ignores commands")
    parser.add_argument("--vanish", action="append", default=[], help="instance id that exits on its first command")
    parser.add_argument("services", nargs="+", help="Service=count")
    args = parser.parse_args()
    wanted = [(name, int(count)) for name, _, count in (item.partition("=") for item in args.services)]
    asyncio.run(main(args.redis, args.metrics, wanted, args.delay, args.ttl, set(args.stuck), set(args.vanish)))
