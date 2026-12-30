"""Data of the summary page: device counts, problems with their start time, and cards.

Plugins describe their own cards and problems in devices/<name>/summary.py (see
devices/summary.py). This module only collects them, so it knows no device types.
"""
import importlib
import importlib.util
import logging
from collections import Counter
from time import time

from devices.readings import Readings, Unavailable, channel_readings, channel_series, sources
from devices.registry import PLUGINS
from devices.summary import (SPANS, Options, card, device_cell, graph, limits_field, row, select, series_field, state_cell, table, text,
                             worst)
from summary_layout import CardLayout

NODES = "nodes"  # the source name of the card listing the nodes
GRAPH = "graph"  # the source name of cards showing chosen readings over time
MAX_SERIES = 24  # on one graph card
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
        self.known_series = {}  # series ID -> (label, unit) as last seen, for devices that are away

    @staticmethod
    def devices(node):
        result = []
        for device_id, info in node.catalog().items():
            plugin = info["plugin"].get("plugin_id")
            if getattr(PLUGINS.get(plugin), "management_plugin", False) and plugin not in MODULES:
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
                           "device_id": device["id"], "text": reason}
                          for key, state, reason in self.explain(device)]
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

    @staticmethod
    def graph_series(layout):
        """The series IDs picked for a graph card."""
        value = layout.options.get("series")
        return list(dict.fromkeys(value))[:MAX_SERIES] if isinstance(value, list) else []

    def recorded(self, node, pages):
        """{series ID: value} now, for all calculated values and whatever the saved graph cards show."""
        catalog = node.catalog()
        readings, values = Readings(catalog), {}
        wanted = {name for page in pages for layout in page.cards or [] if layout.source == GRAPH
                  for name in self.graph_series(layout)}
        for device_id, info in catalog.items():
            if info["plugin"].get("plugin_id") == "calculated_values":
                wanted.update(f"{device_id}/{key}" for key in readings.of(device_id))
        for name in wanted:
            for _, end, device_id, key in sources(name, self.channels(node))[-1:]:
                try:
                    if end is None:
                        values[f"{device_id}/{key}"] = readings.value(device_id, key)
                except Unavailable:
                    pass
        return values

    @staticmethod
    def channels(node):
        return node.value_history.names.channels if node.value_history else {}

    def channel_choices(self, node, readings):
        """What a graph can show by the names of channels, as /api/readings lists readings."""
        choices = []
        for logical, part, device_id, key in channel_readings(readings, self.channels(node)):
            label, unit, value = readings.of(device_id)[key]
            choices.append({"key": channel_series(logical, part, key).partition("/")[2],
                            "label": f"{logical} {label}", "unit": unit, "value": value})
        return choices

    def graph_card(self, layout, node):
        catalog = node.catalog()
        readings, series = Readings(catalog), []
        channels = {f"channel/{item['key']}": (item["label"], item["unit"])
                    for item in self.channel_choices(node, readings)}
        for name in self.graph_series(layout):
            if name in channels:
                self.known_series[name] = channels[name]
            device_id, _, key = name.partition("/")
            found = readings.of(device_id).get(key)
            if found:
                own = catalog[device_id]["plugin"].get("plugin_id") == "calculated_values"
                label = found[0] if own else f"{device_id.split(':')[-1]} {found[0]}"
                self.known_series[name] = (label, found[1])
            series.append((name, *self.known_series.get(name, (name, ""))))
        options = Options(layout.options)
        limits = {unit: options.limits(unit) for unit in {unit for _, _, unit in series}}
        limits = {unit: ends for unit, ends in limits.items() if ends != (None, None)}
        blocks = [graph(series, options.span(), limits)] if series else [
            text("右の設定で、グラフにする値を選んでください")]
        return {"title": "グラフ", "subtitle": "", "wide": True, "state": None, "device_id": None, "blocks": blocks}

    @staticmethod
    def automatic(devices):
        """The cards of a page nobody arranged: every kind of device present, then the nodes."""
        plugins = sorted({d["plugin"] for d in devices},
                         key=lambda name: (getattr(MODULES.get(name), "ORDER", 100), str(name)))
        return [CardLayout(source=str(name)) for name in [*plugins, NODES]]

    @staticmethod
    def members(layout, devices):
        kind = [d for d in devices if d["plugin"] == layout.source]
        return kind if layout.devices is None else [d for d in kind if d["id"] in layout.devices]

    def cards(self, layouts, devices, nodes, reports, node=None):
        """Drawable cards; "index" is the position of the layout entry each one came from."""
        result = []
        for index, layout in enumerate(layouts):
            if layout.source == NODES:
                drawn = [self.node_card(nodes, devices, reports)]
            elif layout.source == GRAPH:
                drawn = [self.graph_card(layout, node)]
            else:
                drawn = self.device_cards(layout, self.members(layout, devices))
            for item in drawn:
                result.append({**item, "index": index, "title": layout.title or item["title"],
                               "width": layout.width or (2 if item["wide"] else 1)})
        return result

    def device_cards(self, layout, members):
        missing = sorted(set(layout.devices or ()) - {d["id"] for d in members})
        note = [text(f"接続していない機器：{'、'.join(missing)}")] if missing else []
        if not members:
            return [{"title": layout.source, "subtitle": "", "wide": False, "state": "unknown", "device_id": None,
                     "blocks": note or [text("機器がありません")]}]
        build = getattr(MODULES.get(layout.source), "cards", None)
        try:
            drawn = build(members, Options(layout.options)) if build else [self.plain_card(layout.source, members)]
        except Exception:  # monitor values come from other nodes, possibly of another version
            LOG.debug("summary cards of %s failed", layout.source, exc_info=True)
            drawn = [self.plain_card(layout.source, members)]
        drawn[-1]["blocks"] += note
        return drawn

    def fields(self, layout, devices):
        """What the editor offers for a card, as declared by its plugin."""
        if layout.source == GRAPH:
            units = dict.fromkeys(self.known_series.get(name, ("", ""))[1] for name in self.graph_series(layout))
            return [series_field("series", "グラフにする値"), select("span", "期間", SPANS),
                    *(limits_field(unit, f"縦軸の範囲（{unit or '単位なし'}）") for unit in units)]
        build = getattr(MODULES.get(layout.source), "options", None)
        try:
            return build(self.members(layout, devices)) if build else []
        except Exception:
            LOG.debug("summary options of %s failed", layout.source, exc_info=True)
            return []

    def sources(self, devices):
        """Kinds of card that can be added now."""
        titles = {layout.source: self.cards([layout], devices, {}, {})[0]["title"]
                  for layout in self.automatic(devices)[:-1]}
        return [*({"source": source, "title": title, "devices": [d["id"] for d in devices if d["plugin"] == source]}
                  for source, title in titles.items()), {"source": NODES, "title": "ノード", "devices": []},
                {"source": GRAPH, "title": "グラフ", "devices": []}]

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

    def payload(self, node, cards=None, editing=False):
        """Everything the page draws. cards: a list of CardLayout, or None for the automatic ones."""
        devices = self.devices(node)
        nodes = self.nodes(node, devices)
        reports = self.reports(node, devices, nodes)
        layouts = self.automatic(devices) if cards is None else cards
        counts = dict.fromkeys(("critical", "warning", "unknown", "healthy", "undefined"), 0)
        for device in devices:
            counts[device["state"] if device["state"] in counts else "unknown"] += 1
        # Counts and problems always cover every device, whatever cards the page has.
        result = {"now": time(), "node_id": node.node_id, "counts": counts, "total": len(devices),
                  "problems": self.problems(devices, nodes, reports),
                  "cards": self.cards(layouts, devices, nodes, reports, node)}
        if editing:
            result.update(layout=[layout.model_dump() for layout in layouts], sources=self.sources(devices),
                          fields=[self.fields(layout, devices) for layout in layouts])
        return result
