"""Put back what nestdaq writes to a process's health key only once, when the process starts.

DaqServicePlugin::Register writes the whole hash; ResetTtl afterwards renews only its age. When the
renewals stop for longer than --max-ttl (a network outage), the key expires and comes back without
hostIp, and a peer connecting to such a process may crash. The other keys that expire are either
rewritten by the renewals (fair-mq-state, updatedTime, presence) or by the next INIT DEVICE (channel:*,
socket:*), so the health key is the only one that needs help.

What was there is remembered in memory only, together with the uuid nestdaq draws for each process. The
presence key carries the same uuid and is renewed by the running process, so it tells whether the
process there now is still the one that was remembered.
"""
from .model import TOP, join

FIELDS = ("uuid", "hostIp", "hostName", "instanceID", "serviceName", "createdTime")

# Checked and written in one step on the server: only for the same, live process, only into a key that
# exists and will expire, and never over a value that is there.
RESTORE = """
if redis.call('GET', KEYS[2]) ~= ARGV[1] or redis.call('PTTL', KEYS[1]) <= 0
   or redis.call('HEXISTS', KEYS[1], 'hostIp') == 1 then
  return 0
end
for i = 2, #ARGV, 2 do redis.call('HSETNX', KEYS[1], ARGV[i], ARGV[i + 1]) end
return 1
"""


class Identities:
    def __init__(self):
        self.known = {}  # (service, instance) -> the FIELDS last seen complete
        self.refused = set()  # without an address after the last refresh

    def restorable(self, name):
        """Whether the next refresh is expected to put back the address of this process."""
        return name in self.known and name not in self.refused

    async def refresh(self, client, instances, sep=":"):
        """Remember every process that has its address, restore those that lost it: {(service, instance): ip}."""
        if not instances:
            return {}
        keys = {name: (join(TOP, *name, "health", sep=sep), join(TOP, *name, "presence", sep=sep))
                for name in instances}
        async with client.pipeline(transaction=True) as pipe:
            for health, presence in keys.values():
                pipe.hmget(health, *FIELDS)
                pipe.get(presence)
            values = iter(await pipe.execute())
        restored, refused = {}, set()
        for name, (health, presence) in keys.items():
            found, uuid = dict(zip(FIELDS, next(values))), next(values)
            if not found["hostIp"]:
                refused.add(name)
            if not uuid:  # no presence key: nestdaq has none for a process started with its own --id
                continue
            if found["hostIp"]:
                # Without a uuid the address was put back by hand, for the process that is running.
                if found["uuid"] in (None, uuid):
                    self.known[name] = {**{field: value for field, value in found.items() if value}, "uuid": uuid}
                continue
            saved = self.known.get(name)
            if saved and saved["uuid"] == uuid and await client.eval(
                    RESTORE, 2, health, presence, uuid, *(part for item in saved.items() for part in item)):
                restored[name] = saved["hostIp"]
        self.refused = refused - restored.keys()
        return restored
