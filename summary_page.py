"""Data of the summary page: device counts, problems with their start time, and cards.

Plugins describe their own cards and problems in devices/<name>/summary.py (see
devices/summary.py). This module only collects them, so it knows no device types.
"""
import importlib
import importlib.util
import logging
from collections import Counter
from time import time

from devices.registry import PLUGINS
from devices.summary import card, device_cell, row, state_cell, table, worst

LOG = logging.getLogger(__name__)
PROBLEM_ORDER = {"critical": 0, "warning": 1, "unknown": 2}
STATE_TEXT = {"critical": "異常", "warning": "注意", "unknown": "状態が不明"}


def load_modules():
    modules = {}
    for name in PLUGINS:
        try:
            if importlib.util.find_spec(f"devices.{name}.summary"):
                modules[name] = importlib.import_module(f"devices.{name}.summary")
        except Exception:
            LOG.exception("Ignoring invalid summary module: %s", name)
    return modules


MODULES = load_modules()


class Summary:
    def __init__(self):
        self.since = {}  # problem key -> (first seen, whether the start itself was seen)
        self.connected = set()  # device and node IDs connected at the last observation

    @staticmethod
    def devices(node):
        result = []
        for device_id, info in node.catalog().items():
            plugin = info["plugin"].get("plugin_id")
            if getattr(PLUGINS.get(plugin), "management_plugin", False):
                continue  # these only combine other devices
            result.append({"id": device_id, "name": device_id.split(":")[-1], "node": device_id.split(":")[0],
                           "plugin": plugin, "connected": info["connected"],
                           "state": info.get("state", "unknown") if info["connected"] else "unknown",
                           "monitors": info.get("monitors") or {}})
        # Cards show the short instance name unless two devices of a plugin share it.
        names = Counter((d["plugin"], d["name"]) for d in result)
        for device in result:
            if names[device["plugin"], device["name"]] > 1:
                device["name"] = device["id"]
        return result

    @staticmethod
    def nodes(node, devices):
        """{node ID: connected}, for this node and every node known below it."""
        connected = {*node.subtree(), *node.children, *(d["node"] for d in devices if d["connected"])}
        lost = {child for child, info in node.child_states.items()
                if not info["connected"] and node.reconnected_via(child) is None}
        known = (connected | lost | {d["node"] for d in devices}) - {"", node.node_id}
        return {name: name in connected for name in [node.node_id, *sorted(known)] if name}

    @staticmethod
    def reports(node, devices, nodes):
        """{direct child: state} where a child reports trouble that nothing visible here explains.

        A child's state also covers what it alone knows, such as the loss of a node without devices.
        """
        result = {}
        for child, info in node.child_states.items():
            if not info["connected"] or info["state"] not in PROBLEM_ORDER:
                continue
            below = {child, *node.child_subtrees.get(child, ()),
                     *(key.split(":")[0] for key in node.advertisements.get(child, ()))}
            if not (any(not nodes.get(name, True) for name in below)
                    or any(d["node"] in below and d["state"] in PROBLEM_ORDER for d in devices)):
                result[child] = info["state"]
        return result

    @staticmethod
    def explain(device):
        explain = getattr(MODULES.get(device["plugin"]), "problems", None)
        try:
            found = list(explain(device)) if explain else []
        except Exception:
            LOG.debug("summary of %s failed", device["id"], exc_info=True)
            found = []
        return found or [("state", device["state"], STATE_TEXT.get(device["state"], device["state"]))]

    def problems(self, devices, nodes, reports=None):
        found = []
        for name, connected in nodes.items():
            if not connected:
                count = sum(d["node"] == name for d in devices)
                found.append({"id": name, "key": "node", "state": "unknown", "device_id": None,
                              "source": f"{name}（{count} 台）" if count else name,
                              "text": "ノードとの接続が切れています"
                                      + ("。値は最後に受信したものです" if count else "")})
        for name, state in (reports or {}).items():
            found.append({"id": name, "key": f"report:{state}", "state": state, "device_id": None, "source": name,
                          "text": f"ノードが「{STATE_TEXT[state]}」を報告しています。配下のノードの切断など、"
                                  "ここに出ていない原因が考えられます"})
        for device in devices:
            if device["connected"] and device["state"] in PROBLEM_ORDER:
                found += [{"id": device["id"], "key": key, "state": state, "source": device["id"],
                           "device_id": device["id"], "text": text}
                          for key, state, text in self.explain(device)]
        return self.date(found, devices, nodes)

    def date(self, found, devices, nodes):
        """Add when each problem started, as far as this node saw it."""
        now, since = time(), {}
        for problem in found:
            key = (problem.pop("id"), problem.pop("key"))
            # Connected and without this problem a moment ago: it started just now. Otherwise
            # (this node just started, or the device just came back) it may be older.
            since[key] = self.since.get(key) or (now, key[0] in self.connected)
            problem["since"], problem["exact"] = since[key]
        self.since = since
        self.connected = ({d["id"] for d in devices if d["connected"]}
                          | {name for name, connected in nodes.items() if connected})
        return sorted(found, key=lambda p: (PROBLEM_ORDER.get(p["state"], 3), -p["since"]))

    def observe(self, node):
        """Called every second so that start times do not depend on the page being open."""
        try:
            devices = self.devices(node)
            nodes = self.nodes(node, devices)
            self.problems(devices, nodes, self.reports(node, devices, nodes))
        except Exception:  # must never stop the node's monitoring loop
            LOG.exception("summary observation failed")

    def cards(self, devices):
        groups = {}
        for device in devices:
            groups.setdefault(device["plugin"], []).append(device)
        result = []
        for plugin in sorted(groups, key=lambda name: (getattr(MODULES.get(name), "ORDER", 100), str(name))):
            members = groups[plugin]
            build = getattr(MODULES.get(plugin), "cards", None)
            try:
                result += build(members) if build else [self.plain_card(plugin, members)]
            except Exception:  # monitor values come from other nodes, possibly of another version
                LOG.debug("summary cards of %s failed", plugin, exc_info=True)
                result.append(self.plain_card(plugin, members))
        return result

    @staticmethod
    def plain_card(plugin, devices):
        return card(str(plugin), devices, [
            table(["機器", "状態"], [row([d["name"], device_cell(d)], d, link=True) for d in devices])])

    @staticmethod
    def node_card(nodes, devices, reports):
        rows, states = [], []
        for name, connected in nodes.items():
            members = [d for d in devices if d["node"] == name]
            state = "unknown" if not connected else worst([d["state"] for d in members]) if members else "healthy"
            state = reports.get(name, state)
            states.append(state)
            rows.append({**row([name, state_cell(state, None if connected else "切断"), str(len(members))]),
                         "stale": not connected})
        return {"title": "ノード", "subtitle": f"{len(nodes)} 台", "wide": False, "state": worst(states),
                "device_id": None, "blocks": [table(["ノード", "状態", ">機器"], rows)]}

    def payload(self, node):
        devices = self.devices(node)
        nodes = self.nodes(node, devices)
        reports = self.reports(node, devices, nodes)
        counts = dict.fromkeys(("critical", "warning", "unknown", "healthy", "undefined"), 0)
        for device in devices:
            counts[device["state"] if device["state"] in counts else "unknown"] += 1
        return {"now": time(), "node_id": node.node_id, "counts": counts, "total": len(devices),
                "problems": self.problems(devices, nodes, reports),
                "cards": [*self.cards(devices), self.node_card(nodes, devices, reports)]}
