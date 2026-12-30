"""Find processes that are RUNNING while no data goes through them.

RUNNING only says that a process was told to run. AmQStrTdcSampler, for example, stays RUNNING for the whole
run when it could not connect to its board, or when the board closed the connection. What does tell is the
rate in MB/s every process reports once a second (metrics:mb).

Messages are no proof of data: after a second without data from its board, AmQStrTdcSampler sends an empty
message. So empty messages mean "connected, but the board is silent", and no message at all means that it is
not connected or cannot send.
"""
SILENT, BLOCKED, STARVED = "silent", "blocked", "starved"
SAMPLER = "AmQStrTdcSampler"


def classify(channels):
    """Where the data stops in a process with these channel rates; None if it flows or cannot be told."""
    def rate(key):
        values = [channel[key] for channel in channels.values() if key in channel]
        return sum(values) if values else None
    into, out = rate("mb_in"), rate("mb_out")
    if out or (out is None and into) or (into is None and out is None):
        return None
    if into is None:
        return SILENT
    return BLOCKED if into else STARVED


def describe(kind, service, empty):
    if kind == BLOCKED:
        return "入力はあるのに出力がない"
    if kind == STARVED:
        return "入力がない"
    if service != SAMPLER:
        return "データを出していない"
    if empty:
        return "ボードにはつながっているが、ボードがデータを出していない（heartbeat frame とクロックを確認）"
    return "ボードにつながっていないか、送信が詰まっている（つながっていなければ、ランを停止して開始し直すとつなぎ直す）"


class DataFlow:
    def __init__(self):
        self.stopped = {}  # (service, instance) -> {"kind", "since" (monotonic), "at" (unix), "empty", "told"}
        self.passed = set()  # processes that have put out data: only these can be BLOCKED

    def update(self, instances, metrics, now, at):
        """Take in one reading of processes that should have data; an empty one forgets all.

        Returns the reported processes whose data came back: seen flowing, not merely no longer seen.
        """
        found, flowing = {}, set()
        for (service, instance), item in instances.items():
            channels = metrics.get(instance, {}).get("channels", {})
            if any(channel.get("mb_out") for channel in channels.values()):
                self.passed.add((service, instance))
            kind = classify(channels) if item["state"] == "RUNNING" else None
            if item["state"] == "RUNNING" and kind is None and any(
                    channel.get("mb_in") or channel.get("mb_out") for channel in channels.values()):
                flowing.add((service, instance))
            # A filter that lets nothing pass, or an output nobody reads, is not a fault.
            if kind is None or kind == BLOCKED and (service, instance) not in self.passed:
                continue
            entry = self.stopped.get((service, instance)) or {"since": now, "at": at, "empty": False, "told": False}
            entry["kind"] = kind
            entry["empty"] = entry["empty"] or any(channel.get("msg_out") for channel in channels.values())
            found[(service, instance)] = entry
        resumed = {name: entry for name, entry in self.stopped.items() if entry["told"] and name in flowing}
        self.stopped = found
        return resumed

    def lasting(self, seconds, now):
        """{process: entry} without data for this long, those where the data stops first."""
        order = (SILENT, BLOCKED, STARVED)
        return dict(sorted(((name, entry) for name, entry in self.stopped.items() if now - entry["since"] >= seconds),
                           key=lambda item: (order.index(item[1]["kind"]), item[0])))
