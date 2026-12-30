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
import uuid

import redis.asyncio as aioredis

# change_state command -> sequence of states it leads through, from any state before it.
ORDER = ["IDLE", "INITIALIZING DEVICE", "INITIALIZED", "BINDING", "BOUND", "CONNECTING", "DEVICE READY",
         "INITIALIZING TASK", "READY", "RUNNING"]
TARGET = {"INIT DEVICE": "INITIALIZED", "BIND": "BOUND", "CONNECT": "DEVICE READY", "INIT TASK": "READY", "RUN": "RUNNING"}


class Instance:
    def __init__(self, service, index):
        self.service, self.id = service, f"{service}-{index}"
        self.state = "IDLE"
        self.blind = False  # overlooks one peer in INIT DEVICE
        self.uuid = str(uuid.uuid4())
        self.anonymous = False  # started with its own --id: nestdaq then has no presence key
        self.late = 0.0  # seconds between showing BOUND and publishing its addresses

    def key(self, name):
        return f"daq_service:{self.service}:{self.id}:{name}"


async def set_state(client, metrics, instance, state, ttl):
    instance.state = state
    await client.setex(instance.key("fair-mq-state"), ttl, state)
    await metrics.hset("metrics:state", instance.id, state)


async def renew(client, instance, ttl):
    """DaqServicePlugin::ResetTtl: everything but what Register wrote to the health key."""
    await client.hset(instance.key("health"), mapping={"updatedTime": "2026-12-21 00:00:00", "uptime": "1000"})
    if not instance.anonymous:
        await client.setex(instance.key("presence"), ttl, instance.uuid)
    await client.setex(instance.key("fair-mq-state"), ttl, instance.state)
    await client.setex(instance.key("updatedTime"), ttl, "2026-12-21 00:00:00")
    await client.expire(instance.key("health"), ttl)


async def links(client, instance):
    """[(own channel, method, peer service, peer channel)] from the topology in Redis."""
    result = []
    for key in sorted([key async for key in client.scan_iter("daq_service:topology:link:*")]):
        ends = [end.split(":") for end in key[len("daq_service:topology:link:"):].split(",")]
        for (service, channel), peer in (ends, ends[::-1]):
            if service == instance.service:
                method = await client.hget(f"daq_service:topology:endpoint:{service}:{channel}", "method")
                result.append((channel, method, *peer))
    return result


async def entered(client, instance, state):
    """TopologyConfig's work in a state, done after the state is shown (as in DaqServicePlugin)."""
    if state == "INITIALIZING DEVICE":
        for channel, method, service, peer_channel in await links(client, instance):
            peers = sorted([key.split(":")[2] async for key in client.scan_iter(f"daq_service:{service}:*:fair-mq-state")])
            await client.hset(instance.key(f"channel:{channel}"), mapping={"method": method, "bound": "0"})
            await client.rpush(instance.key(f"channel:{channel}:peer"), *(
                f"daq_service:{service}:{peer}:channel:{peer_channel}" for peer in peers[instance.blind:]))
    elif state == "BOUND":
        await asyncio.sleep(instance.late)
        mine = await links(client, instance)
        # nestdaq marks a bound channel without a link too, and never deletes that key again.
        async for key in client.scan_iter(f"daq_service:topology:endpoint:{instance.service}:*"):
            channel = key.split(":")[4]
            if channel not in [item[0] for item in mine] and await client.hget(key, "method") == "bind":
                await client.hset(instance.key(f"channel:{channel}"), "bound", "1")
        for channel, method, *_ in mine:
            if method == "bind":
                await client.hset(instance.key(f"socket:chans.{channel}.0"), "address", "tcp://127.0.0.1:22000")
                await client.hset(instance.key(f"channel:{channel}"), "bound", "1")
        for channel, method, *_ in mine:
            if method == "connect":
                for peer in await client.lrange(instance.key(f"channel:{channel}:peer"), 0, -1):
                    while await client.hget(peer, "bound") != "1":
                        await asyncio.sleep(0.05)
                await client.hset(instance.key(f"socket:chans.{channel}.0"), "address", "tcp://127.0.0.1:22000")
    elif state == "IDLE":
        for kind in ("channel", "socket"):
            async for key in client.scan_iter(instance.key(f"{kind}:*")):
                if kind == "socket" or await client.type(key) == "list" or await client.hget(key, "method"):
                    await client.delete(key)


async def transition(client, metrics, instance, command, delay, ttl):
    if command in TARGET:
        target = ORDER.index(TARGET[command])
        if instance.state not in ORDER:
            return
        for state in ORDER[ORDER.index(instance.state) + 1: target + 1]:
            await asyncio.sleep(delay)
            await set_state(client, metrics, instance, state, ttl)
            await entered(client, instance, state)
    elif command == "STOP" and instance.state == "RUNNING":
        await asyncio.sleep(delay)
        await set_state(client, metrics, instance, "READY", ttl)
    elif command in ("RESET DEVICE", "RESET TASK"):
        await asyncio.sleep(delay)
        if command == "RESET DEVICE":
            await entered(client, instance, "IDLE")
        await set_state(client, metrics, instance, "IDLE" if command == "RESET DEVICE" else "DEVICE READY", ttl)
    elif command == "END":
        await asyncio.sleep(delay)
        await client.delete(instance.key("fair-mq-state"), instance.key("updatedTime"), instance.key("health"),
                            instance.key("presence"))
        instance.state = "GONE"


async def main(url, metrics_url, services, delay, ttl, stuck, vanish=frozenset(),
               blind=frozenset(), late=0.0, anonymous=False):
    client = aioredis.Redis.from_url(url, decode_responses=True)
    metrics = aioredis.Redis.from_url(metrics_url or url, decode_responses=True)
    instances = [Instance(service, index) for service, count in services for index in range(count)]
    for instance in instances:
        instance.blind, instance.late, instance.anonymous = instance.id in blind, late, anonymous
        await set_state(client, metrics, instance, "IDLE", ttl)
        await client.hset(instance.key("health"), mapping={"hostName": "localhost", "hostIp": "127.0.0.1",
                                                            "uptime": "0", "serviceName": instance.service,
                                                            "instanceID": instance.id, "uuid": instance.uuid,
                                                            "createdTime": "2026-12-21 00:00:00"})
        await renew(client, instance, ttl)
    pubsub = client.pubsub()
    await pubsub.subscribe("daqctl")

    async def heartbeat():
        while True:
            for instance in instances:
                # A test cuts a process off from Redis by adding its id to the set fake:offline.
                if instance.state == "GONE" or await client.sismember("fake:offline", instance.id):
                    continue
                await renew(client, instance, ttl)
                running = instance.state == "RUNNING"
                rate = random.uniform(900, 1100) if running else 0.0
                await metrics.hset("metrics:cpu-stat", instance.id, random.uniform(1, 5) + (40 if running else 0))
                await metrics.hset("metrics:ram-stat", instance.id, 120.0)
                # A test stops the data of a process by adding its id to fake:silent (no messages) or
                # fake:empty (only empty ones, as AmQStrTdcSampler sends when its board is silent).
                empty = await client.sismember("fake:empty", instance.id)
                silent = empty or await client.sismember("fake:silent", instance.id)
                size = 0.0 if silent else rate / 1000
                if silent:
                    rate = 1.0 if empty and running else 0.0
                # A process named ...Sampler is a source: it has no input.
                channels = ["data[0].out"] + ["in[0].in"] * (not instance.service.endswith("Sampler"))
                await metrics.hset("metrics:num-msg", mapping={f"{instance.id}:{name}": rate for name in channels})
                await metrics.hset("metrics:mb", mapping={f"{instance.id}:{name}": size for name in channels})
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
    parser.add_argument("--blind", action="append", default=[], help="instance id that overlooks one of its peers")
    parser.add_argument("--anonymous", action="store_true", help="as if started with --id: no presence key")
    parser.add_argument("--late", type=float, default=0.0, help="seconds from BOUND to publishing the addresses")
    parser.add_argument("services", nargs="+", help="Service=count")
    args = parser.parse_args()
    wanted = [(name, int(count)) for name, _, count in (item.partition("=") for item in args.services)]
    asyncio.run(main(args.redis, args.metrics, wanted, args.delay, args.ttl, set(args.stuck), set(args.vanish),
                     set(args.blind), args.late, args.anonymous))
