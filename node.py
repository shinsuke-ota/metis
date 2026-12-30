"""One node implementation for root, intermediate and device nodes."""
import asyncio
import hashlib
import json
import logging
import os
import re
import sqlite3
import uuid
from collections import deque
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic, time
from urllib.parse import unquote, urlsplit

import websockets
from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import operation_log
import protocol
from protocol import ProtocolError
from devices.base import DeviceStatus
from devices import programs
from devices.registry import PLUGINS, create_device
from state_policy import STATES, evaluate
from history_import import check_file
from history_store import DatabaseError, HistoryStore, check_target
from value_history import ValueHistory
import summary_layout
from devices.readings import Readings, sources
from summary_page import MAX_SERIES, Summary
from trends import KEEP, LONGEST, Trends

ROOT = Path(__file__).resolve().parent
METIS_VERSION = "0.1.0"
log = logging.getLogger("metis.node")
DEFAULT_REQUEST_TIMEOUT = 5.0
MAX_REQUEST_TIMEOUT = 3600.0
# Each hop gives its child slightly less time than it waits itself, so that the
# node nearest the failure reports it instead of every ancestor timing out at once.
HOP_MARGIN = 0.2
DB_PATH = Path(os.getenv("NODE_DB", "node.sqlite3"))
MANAGEMENT_PLUGINS = tuple(name for name, factory in PLUGINS.items()
                           if getattr(factory, "management_plugin", False))


def registrations(config):
    return {**dict.fromkeys(config["device_instances"], config["device_plugin"]),
            **config["management_plugins"]}


def public_config(config):
    environment_dirs = [item for item in os.getenv("METIS_PROCESS_ALLOWED_DIRS", "").split(os.pathsep) if item.strip()]
    return {**config, "available_plugins": list(PLUGINS), "available_management_plugins": MANAGEMENT_PLUGINS,
            "environment_program_dirs": environment_dirs,
            "management_publication_defaults": {
                name: getattr(PLUGINS[name], "publish_by_default", True) for name in MANAGEMENT_PLUGINS}}



def monitor_mode(value):
    """"both" dates from when values were also sent again periodically; what is recorded is every change."""
    return "change" if value == "both" else value


def load_config():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        values = dict(db.execute("SELECT key, value FROM config"))
    defaults = {
        "node_id": "", "parent_ws": "", "device_plugin": "",
        "monitor_db": os.getenv("NODE_MONITOR_DB", ""),
        "history_import": "",
        "monitor_mode": os.getenv("NODE_MONITOR_MODE", "change"),
        "monitor_interval": os.getenv("NODE_MONITOR_INTERVAL", "60"),
        "request_timeout": os.getenv("NODE_REQUEST_TIMEOUT", str(DEFAULT_REQUEST_TIMEOUT)),
    }
    if values.get("history_store"):  # for a while there were two, the older of them in monitor_db
        moved = {"monitor_db": values["history_store"], "history_import": values.get("monitor_db", ""), "history_store": ""}
        save_config(moved)
        values.update(moved)
    config = {key: values.get(key, default) for key, default in defaults.items()}
    config.update(device_instances=json.loads(values.get("device_instances", "[]")),
                  management_plugins=json.loads(values.get("management_plugins", "{}")),
                  management_publication=json.loads(values.get("management_publication", "{}")),
                  tab_visibility=json.loads(values.get("tab_visibility", "{}")),
                  allowed_program_dirs=json.loads(values.get("allowed_program_dirs", "[]")))
    config["monitor_mode"] = monitor_mode(config["monitor_mode"])
    programs.configured_dirs = config["allowed_program_dirs"]
    return config


def save_config(values):
    with sqlite3.connect(DB_PATH) as db:
        db.executemany("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                       ((key, value if isinstance(value, str) else json.dumps(value))
                        for key, value in values.items()))


def settings_key(plugin, instance):
    return f"settings:{plugin}:{instance}"


def make_device(name, instance):
    device = create_device(name)
    if device and callable(getattr(device, "restore_settings", None)):
        key = settings_key(name, instance)
        settings = getattr(device, "settings", None)
        with sqlite3.connect(DB_PATH) as db:
            row = db.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
            if row is None and callable(settings):
                db.execute("INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)",
                           (key, json.dumps(settings())))
                row = db.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
        if row:
            device.restore_settings(json.loads(row[0]))
    return device


def validate_config(values, current):
    node_id = values.node_id.strip()
    parent_ws = values.parent_ws.strip()
    if not re.fullmatch(protocol.NODE_ID_PATTERN, node_id):
        raise HTTPException(422, "node_id must contain 1–100 letters, digits, _ or -")
    if values.device_plugin not in ("", *PLUGINS):
        raise HTTPException(422, "unknown device plugin")
    if parent_ws:
        parsed = urlsplit(parent_ws)
        if parsed.scheme not in ("ws", "wss") or not parsed.hostname or parsed.path != "/ws/children" or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise HTTPException(422, "parent_ws must be ws(s)://host[:port]/ws/children")
    history = {key: getattr(values, key) if getattr(values, key) is not None else current[key]
               for key in ("monitor_db", "history_import", "monitor_mode", "monitor_interval", "request_timeout")}
    history["monitor_db"], history["history_import"] = history["monitor_db"].strip(), history["history_import"].strip()
    if target := history["monitor_db"]:
        try:
            check_target(target)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if history["history_import"] and history["history_import"] != current["history_import"]:
            try:
                check_file(history["history_import"])
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
    try:
        interval = float(history["monitor_interval"])
    except ValueError:
        interval = 0
    history["monitor_mode"] = monitor_mode(history["monitor_mode"])
    if history["monitor_mode"] not in ("change", "periodic") or not 0 < interval < float("inf"):
        raise HTTPException(422, "保存のしかたと正の周期を指定してください")
    if parse_request_timeout(history["request_timeout"]) is None:
        raise HTTPException(422, f"リクエストのタイムアウトは 0 より大きく {MAX_REQUEST_TIMEOUT:g} 秒以下で指定してください")
    instances = current["device_instances"] if values.device_instances is None else values.device_instances
    if values.device_instances is None and not values.device_plugin:
        instances = []
    managers = current["management_plugins"] if values.management_plugins is None else values.management_plugins
    ids = [*instances, *managers]
    if len(ids) != len(set(ids)) or any(
        not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", name) for name in ids
    ):
        raise HTTPException(422, "インスタンス ID は重複しない英数字、_、- で指定してください")
    if instances and (not values.device_plugin or values.device_plugin in MANAGEMENT_PLUGINS):
        raise HTTPException(422, "同種デバイスの登録には担当デバイスの種類を指定してください")
    if any(plugin not in MANAGEMENT_PLUGINS for plugin in managers.values()):
        raise HTTPException(422, "管理プラグインの種類が無効です")
    publication = (current["management_publication"] if values.management_publication is None
                   else values.management_publication)
    if values.management_publication is not None and not publication.keys() <= managers.keys():
        raise HTTPException(422, "公開設定には登録済みの管理インスタンスを指定してください")
    publication = {key: enabled for key, enabled in publication.items() if key in managers}
    visibility = current["tab_visibility"] if values.tab_visibility is None else values.tab_visibility
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,100}:[A-Za-z0-9_-]{1,100}", key) for key in visibility):
        raise HTTPException(422, "タブ表示設定にはノード ID:インスタンス ID を指定してください")
    allowed = current["allowed_program_dirs"] if values.allowed_program_dirs is None else values.allowed_program_dirs
    try:
        allowed = programs.validate_dirs(allowed)
    except ValueError as error:
        raise HTTPException(422, f"プログラムを実行できるディレクトリ: {error}") from None
    return {"node_id": node_id, "parent_ws": parent_ws, "device_plugin": values.device_plugin,
            "device_instances": instances, "management_plugins": managers,
            "management_publication": publication, "tab_visibility": visibility,
            "allowed_program_dirs": allowed, **history}


def parse_request_timeout(value):
    try:
        timeout = float(value)
    except (TypeError, ValueError):
        return None
    return timeout if 0 < timeout <= MAX_REQUEST_TIMEOUT else None


VALUES_FLUSH = 5  # seconds between writes of the value history
STILL_READ = 0.9  # seconds: how often at most the same values are reported as read again
CLOCK_OFFSET = 5  # seconds between the clocks of two nodes that are worth a warning


class Operation(BaseModel):
    operation: str
    parameters: dict = {}
    # Overrides the node's request_timeout for this call (seconds, end to end).
    timeout: float | None = Field(default=None, gt=0, le=MAX_REQUEST_TIMEOUT)
    # Who asked, for the operation log. The X-Metis-Operator header is used when absent.
    operator: str | None = Field(default=None, max_length=100)


class OperationDescriptor(BaseModel):
    description: str
    parameters: dict


class OperationCatalog(BaseModel):
    device_id: str
    connected: bool
    operations: dict[str, OperationDescriptor] | None


class Configuration(BaseModel):
    node_id: str
    parent_ws: str = ""
    device_plugin: str = ""
    device_instances: list[str] | None = None
    management_plugins: dict[str, str] | None = None
    management_publication: dict[str, bool] | None = None
    tab_visibility: dict[str, bool] | None = None
    monitor_db: str | None = None
    history_import: str | None = None
    monitor_mode: str | None = None
    monitor_interval: str | None = None
    request_timeout: str | None = None
    # Directories whose programs plugins such as process and nestdaq may run on this host.
    allowed_program_dirs: list[str] | None = None


def open_history(target, older=""):
    """The database is opened when it is written to: it may be down when the node starts."""
    # A file per destination: what waits for one must not end up in another.
    waiting = DB_PATH.with_suffix(f".waiting-{hashlib.sha256(target.encode()).hexdigest()[:8]}.sqlite3")
    return ValueHistory(HistoryStore(target, waiting), older)


def open_history_at_start(config):
    try:
        return open_history(config["monitor_db"], config["history_import"]) if config["monitor_db"] else None
    except (ImportError, ValueError):  # go on without the history rather than not at all
        log.exception("cannot use the monitor history %s", config["monitor_db"].split("@")[-1])
        return None


class Node:
    def __init__(self):
        self.config = load_config()
        self.node_id = self.config["node_id"]
        self.parent_ws = self.config["parent_ws"]
        self.devices = {key: make_device(plugin, key) for key, plugin in registrations(self.config).items()}
        self.children = {}  # child node ID -> WebSocket
        self.advertisements = {}  # child node ID -> visible descendant catalog
        self.parent = None
        self.parent_version = 1  # protocol version negotiated with the parent
        self.pending = {}  # request ID -> (Future, child node ID)
        self.request_timeout = parse_request_timeout(self.config["request_timeout"])
        if self.request_timeout is None:
            raise ValueError("Invalid NODE_REQUEST_TIMEOUT")
        # Tree topology: node IDs from the root down to the parent, and the
        # node IDs each direct child has announced below itself (itself included).
        self.ancestors = []
        self.child_versions = {}  # child node ID -> negotiated protocol version
        self.child_subtrees = {}  # child node ID -> accepted node IDs
        self.child_blocked = {}  # child node ID -> node IDs refused as duplicates
        self.child_catalog_seq = {}  # child node ID -> last applied catalog seq
        self.conflicts = deque(maxlen=20)
        self.refused = set()  # children being closed for a conflict: forget their devices
        self.upstream_error = None
        self.shutdown_event = asyncio.Event()
        self.changed = asyncio.Condition()
        self.revision = 0
        self.latest = {key: device.monitors() for key, device in self.devices.items()}
        # instance -> {group of items: when it was read, in ms}
        self.read_at = {key: self.read_times(device) for key, device in self.devices.items()}
        self.parent_features = ()
        self.clock_offsets = {}  # node ID -> seconds its clock is ahead of this one, if that is a lot
        self.sample_mode = self.config["monitor_mode"]
        self.sample_interval = float(self.config["monitor_interval"])
        if self.sample_mode not in ("change", "periodic") or not 0 < self.sample_interval < float("inf"):
            raise ValueError("Invalid NODE_MONITOR_MODE or NODE_MONITOR_INTERVAL")
        self.value_history = open_history_at_start(self.config)
        self.storing = None  # the task that writes the history
        self.values_observed = self.values_flushed = float("-inf")
        self.bind_plugin_services(self.devices)
        self.child_states = {}  # direct child ID -> last state and connection flag
        self.state = {"state": "unknown", "reason": "not evaluated", "changed_at": None}
        self.summary = Summary()
        self.summary_layout = summary_layout.load()
        self.trends = Trends(DB_PATH.with_suffix(".trends.sqlite3"))

    def bind_plugin_services(self, devices):
        plugins = registrations(self.config)
        for instance, device in devices.items():
            bind = getattr(device, "bind_value_history", None)
            if callable(bind):
                bind(lambda: self.value_history)
            bind_request = getattr(device, "bind_device_request", None)
            if callable(bind_request):
                bind_request(self.request)
            # A plugin that changes its own settings outside an operation (e.g. after a failed
            # background job) saves them through this, the same way operations are saved.
            bind_saver = getattr(device, "bind_settings_saver", None)
            if callable(bind_saver) and instance in plugins:
                key = settings_key(plugins[instance], instance)
                bind_saver(lambda device=device, key=key: save_config({key: json.dumps(device.settings())}))

    def published(self, device_id):
        instance = device_id.removeprefix(self.node_id + ":")
        plugin = self.config["management_plugins"].get(instance)
        if plugin is None or device_id != self.device_id(instance):
            return True
        return self.config["management_publication"].get(
            instance, getattr(PLUGINS[plugin], "publish_by_default", True))

    def device_id(self, instance):
        return f"{self.node_id}:{instance}"

    @staticmethod
    def instance_status(device):
        try:
            return DeviceStatus(device.status())
        except Exception:
            return DeviceStatus.UNKNOWN

    def device_status(self):
        statuses = {self.instance_status(device) for device in self.devices.values()}
        for status in (DeviceStatus.CRITICAL, DeviceStatus.UNKNOWN, DeviceStatus.WARNING,
                       DeviceStatus.HEALTHY, DeviceStatus.UNDEFINED):
            if status in statuses:
                return status
        return None

    def states(self):
        children = {}
        for child_id, info in self.child_states.items():
            via = self.reconnected_via(child_id) if not info["connected"] else None
            children[child_id] = {**info, "reconnected_via": via,
                                  "included_in_state": via is None}
        return {"node_id": self.node_id, "state": self.state,
                "self": "healthy" if self.node_id else "unknown",
                "device": self.device_status(), "children": children,
                "topology": self.topology(),
                "history": {**self.value_history.store.status(), "import": self.value_history.importer.status()}
                if self.value_history else None}

    # ----- topology: tree-wide duplicate and loop detection -----

    def topology(self):
        return {"protocol_version": protocol.PROTOCOL_VERSION,
                "parent_protocol_version": self.parent_version if self.parent else None,
                "ancestors": self.ancestors, "subtree": sorted(self.subtree()),
                "children": {child_id: {"protocol_version": self.child_versions.get(child_id, 1),
                                        "subtree": sorted(self.child_subtrees.get(child_id, ())),
                                        "blocked": sorted(self.child_blocked.get(child_id, ()))}
                             for child_id in self.children},
                "clock_offsets": self.clock_offsets,
                "upstream_error": self.upstream_error, "conflicts": list(self.conflicts)}

    def subtree(self, exclude=None):
        ids = {self.node_id} if self.node_id else set()
        for child_id in self.children:
            if child_id != exclude:
                ids |= self.child_subtrees.get(child_id, {child_id})
        return ids

    def claimed_elsewhere(self, child_id):
        """Node IDs a child may not announce: ancestors, this node, other branches."""
        return set(self.ancestors) | self.subtree(exclude=child_id)

    def record_conflict(self, kind, node_ids, via):
        entry = {"kind": kind, "node_ids": sorted(node_ids), "via": via,
                 "at": datetime.now(timezone.utc).isoformat()}
        self.conflicts.append(entry)
        log.warning("topology %s: %s via %s", kind, ", ".join(entry["node_ids"]), via)

    def hello_conflict(self, child_id, subtree):
        """Return (close code, reason) if a child must be refused, else None."""
        claimed = set(subtree) | {child_id}
        own = claimed & ({self.node_id} | set(self.ancestors))
        if own:
            return protocol.CLOSE_LOOP, "loop or duplicate of an ancestor: " + ",".join(sorted(own))
        taken = claimed & self.subtree()
        if taken:
            return protocol.CLOSE_DUPLICATE, "duplicate node ID: " + ",".join(sorted(taken))
        return None

    def blocked(self, child_id, device_id):
        blocked = self.child_blocked.get(child_id)
        return bool(blocked) and device_id.split(":", 1)[0] in blocked

    async def send_child(self, child_id, kind, **fields):
        ws = self.children.get(child_id)
        version = self.child_versions.get(child_id, 1)
        if ws is None or (version < 2 and kind not in protocol.V1_TYPES):
            return
        with suppress(RuntimeError, WebSocketDisconnect, OSError):
            await ws.send_json(protocol.message(kind, version, **fields))

    async def send_parent(self, kind, **fields):
        parent = self.parent
        if parent is None or (self.parent_version < 2 and kind not in protocol.V1_TYPES):
            return
        with suppress(websockets.exceptions.ConnectionClosed):
            await parent.send(protocol.encode(kind, self.parent_version, **fields))

    async def close_child(self, child_id, code, reason):
        ws = self.children.get(child_id)
        if ws is not None:
            self.refused.add(child_id)
            with suppress(RuntimeError, WebSocketDisconnect, OSError):
                await ws.close(code=code, reason=reason[:120])

    async def update_child_subtree(self, child_id, announced):
        """Accept a child's subtree, refusing IDs already used elsewhere in the tree."""
        announced = set(announced) | {child_id}
        conflict = announced & self.claimed_elsewhere(child_id)
        if child_id in conflict:
            self.record_conflict("loop", {child_id}, child_id)
            await self.close_child(child_id, protocol.CLOSE_LOOP, f"{child_id} is already in the tree")
            return
        if conflict:
            self.record_conflict("duplicate", conflict, child_id)
            await self.send_child(child_id, "conflict", node_ids=sorted(conflict),
                                  reason="node ID already used elsewhere in the tree")
        accepted = announced - conflict
        if accepted != self.child_subtrees.get(child_id) or conflict != self.child_blocked.get(child_id, set()):
            self.child_subtrees[child_id] = accepted
            self.child_blocked[child_id] = conflict
            await self.update_state()
            await self.notify_change()

    async def resolve_conflict(self, node_ids, reason=""):
        """A parent refused these IDs: disconnect the nodes that carry them."""
        for node_id in node_ids:
            if node_id == self.node_id:
                continue
            if node_id in self.children:
                self.record_conflict("duplicate", {node_id}, node_id)
                await self.close_child(node_id, protocol.CLOSE_DUPLICATE,
                                       reason or "node ID already used elsewhere in the tree")
                continue
            for child_id, subtree in list(self.child_subtrees.items()):
                if node_id in subtree and child_id in self.children:
                    await self.send_child(child_id, "conflict", node_ids=[node_id], reason=reason)

    async def set_ancestors(self, path):
        """Store the route from the root and pass it on; raise on a loop."""
        path = list(path)
        if path == self.ancestors:
            return
        self.ancestors = path
        await self.notify_change()
        if self.node_id and self.node_id in path:
            raise TopologyError(f"loop: {self.node_id} is its own ancestor via {' > '.join(path)}")
        for child_id in list(self.children):
            overlap = self.child_subtrees.get(child_id, {child_id}) & set(path)
            if child_id in overlap:
                self.record_conflict("loop", {child_id}, child_id)
                await self.close_child(child_id, protocol.CLOSE_LOOP, f"{child_id} is an ancestor")
                continue
            if overlap:
                self.record_conflict("duplicate", overlap, child_id)
                await self.resolve_conflict(overlap, "node ID used by an ancestor")
            await self.send_child(child_id, "ancestry", path=[*path, self.node_id])

    def reconnected_via(self, node_id):
        """The connected child through which a disconnected former child is reachable."""
        for child_id in self.children:
            if child_id != node_id and node_id in self.child_subtrees.get(child_id, ()):
                return child_id
        # Version-1 children announce no subtree: fall back to their catalogs.
        for child_id, advertised in self.advertisements.items():
            if child_id != node_id and child_id in self.children and any(
                    info.get("connected") and (key == node_id or key.startswith(node_id + ":"))
                    for key, info in advertised.items()):
                return child_id
        return None

    async def update_state(self):
        children = {key: {"state": info["state"] if info["connected"] else "unknown"}
                    for key, info in self.child_states.items()
                    if info["connected"] or self.reconnected_via(key) is None}
        device_state = self.device_status()
        device_input = None if device_state in (None, DeviceStatus.UNDEFINED) else device_state.value
        status, reason = evaluate("healthy" if self.node_id else "unknown", device_input, children)
        if status not in STATES or not isinstance(reason, str):
            status, reason = "unknown", "invalid state policy result"
        if (status, reason) == (self.state["state"], self.state["reason"]):
            return
        self.state = {"state": status, "reason": reason,
                      "changed_at": datetime.now(timezone.utc).isoformat()}
        await self.notify_change()
        await self.send_parent("state", value=self.state)

    async def close_devices(self, devices=None):
        for device in (self.devices if devices is None else devices).values():
            close = getattr(device, "close", None)
            if callable(close):
                await close()

    async def notify_change(self):
        async with self.changed:
            self.revision += 1
            self.changed.notify_all()

    async def publish_monitors(self):
        if not self.devices or not self.node_id:
            return
        for instance, device in list(self.devices.items()):
            if self.devices.get(instance) is not device:
                continue
            tick = getattr(device, "tick", None)
            if callable(tick):
                tick()
            observe = getattr(device, "observe", None)
            device_id = self.device_id(instance)
            if callable(observe):
                observe(self.catalog(), device_id)
            values = device.monitors()
            changed = values != self.latest.get(instance)
            read_at, known = self.read_times(device), self.read_at.get(instance)
            if not changed and known and abs(read_at[""] - known[""]) < STILL_READ * 1000 \
                    and {**read_at, "": 0} == {**known, "": 0}:
                continue
            self.latest[instance], self.read_at[instance] = values, read_at
            self.observe_values(device_id, values, read_at, self.history_kinds(device))
            if changed:
                await self.notify_change()
            if self.devices.get(instance) is device:
                await self.forward_monitors(device_id, values, read_at, changed)
        await self.update_state()

    @staticmethod
    def read_times(device):
        """When the values of a device were read, in ms. "" stands for all items that no other name covers."""
        times = {"": time()}
        try:
            times.update(getattr(device, "read_times", dict)())
            return {str(name): round(at * 1000) for name, at in times.items()}
        except Exception:  # must never stop the node's monitoring loop
            log.warning("%s gave no valid read times", type(device).__name__)
            return {"": round(time() * 1000)}

    @staticmethod
    def history_kinds(device):
        try:
            return {str(path): str(kind) for path, kind in getattr(device, "history_kinds", dict)().items()}
        except Exception:  # must never stop the node's monitoring loop
            log.warning("%s gave no valid history kinds", type(device).__name__)
            return {}

    def check_clock(self, device_id, read_at):
        """Times are kept as the other node gave them, so its clock has to be right."""
        node_id = device_id.split(":", 1)[0]
        offset = read_at[""] / 1000 - time() if "" in read_at else 0
        if abs(offset) < CLOCK_OFFSET:
            self.clock_offsets.pop(node_id, None)
            return
        if node_id not in self.clock_offsets:
            log.warning("the clock of %s differs by %.1f s; its values are recorded with its own times",
                        node_id, offset)
        self.clock_offsets[node_id] = round(offset, 1)

    async def record_trends(self):
        try:
            self.trends.record(self.summary.recorded(self, self.summary_layout.pages))
            if self.trends.full:
                await asyncio.to_thread(self.trends.flush)
        except Exception:  # must never stop the node's monitoring loop
            log.exception("recording trends failed")

    def observe_values(self, device_id, values, read_at=None, kinds=None):
        """Hand values and their times to the history at once; with periodic recording only record_values() does."""
        if self.value_history and self.sample_mode != "periodic":
            self.value_history.observe(device_id, values, read_at=read_at, kinds=kinds)

    async def record_values(self):
        """Called every second. What changed in between is already waiting: see observe_values()."""
        history, now = self.value_history, monotonic()
        if history is None:
            return
        try:
            if self.sample_mode != "periodic" or now - self.values_observed >= self.sample_interval:
                self.values_observed = now
                history.observe_catalog(self.catalog())
            if now - self.values_flushed >= VALUES_FLUSH and (self.storing is None or self.storing.done()):
                self.values_flushed = now
                # Not waited for: an unreachable database must not hold up the monitoring.
                self.storing = asyncio.create_task(self.store_values(history))
        except Exception:  # must never stop the node's monitoring loop
            log.exception("recording monitor values failed")

    @staticmethod
    async def store_values(history):
        try:
            await asyncio.to_thread(history.flush)
        except Exception:
            log.exception("writing the monitor history failed")

    async def forward_monitors(self, device_id, values, read_at=None, changed=True):
        """Pass values on, or only the time when they were read again and are the same."""
        if not self.published(device_id):
            return
        times = {"read_at": read_at} if read_at and protocol.FEATURE_READ_TIMES in self.parent_features else {}
        if changed:
            await self.send_parent("monitor", device_id=device_id, monitors=values, **times)
        elif times:
            await self.send_parent("read_times", device_id=device_id, **times)

    async def receive_monitors(self, child_id, message):
        device_id = message.get("device_id")
        values = message.get("monitors")
        advertised = self.advertisements.get(child_id, {})
        if device_id not in advertised or not isinstance(values, dict) or self.blocked(child_id, device_id):
            return
        info, read_at = advertised[device_id], message.get("read_at")
        changed = info["monitors"] != values
        if not changed and info.get("read_at") == read_at:
            return
        info["monitors"] = values
        if read_at is None:
            info.pop("read_at", None)
        else:
            info["read_at"] = read_at
            self.check_clock(device_id, read_at)
        self.observe_values(device_id, values, read_at, info.get("history_kinds"))
        if changed:
            await self.notify_change()
        await self.forward_monitors(device_id, values, read_at, changed)
        if changed:
            await self.publish_monitors()

    async def receive_read_times(self, child_id, message):
        info = self.advertisements.get(child_id, {}).get(message["device_id"])
        if info is not None:
            await self.receive_monitors(child_id, {**message, "monitors": info["monitors"]})

    def catalog(self):
        devices = {}
        if self.node_id:
            for instance, device in self.devices.items():
                manifest = dict(device.manifest)
                entry = manifest["entry"]
                manifest["revision"] = hashlib.sha256(device.assets[entry].encode("utf-8")).hexdigest()
                device_id = self.device_id(instance)
                state = self.instance_status(device).value
                devices[device_id] = {"id": device_id, "connected": True, "plugin": manifest,
                                      "assets": device.assets, "monitors": self.latest.get(instance, {}),
                                      "state": state}
                if kinds := self.history_kinds(device):
                    devices[device_id]["history_kinds"] = kinds
                if instance in self.read_at:
                    devices[device_id]["read_at"] = self.read_at[instance]
        local_ids = set(devices)
        for child_id, advertised in self.advertisements.items():
            for device_id, info in advertised.items():
                if self.blocked(child_id, device_id):
                    continue
                # A remembered disconnected route must not hide a live route
                # after a device is moved under another child node.
                if device_id not in local_ids and device_id != self.node_id and (device_id not in devices or
                        (not devices[device_id]["connected"] and info["connected"])):
                    devices[device_id] = info
        return devices

    def route(self, device_id):
        for child_id, advertised in self.advertisements.items():
            if device_id in advertised and advertised[device_id]["connected"] and child_id in self.children \
                    and not self.blocked(child_id, device_id):
                return child_id
        return None

    # ----- catalog replication -----

    @staticmethod
    def valid_entries(devices, child_id):
        valid = {}
        for device_id, info in devices.items():
            if isinstance(device_id, str) and protocol.valid_catalog_entry(info):
                info.setdefault("monitors", {})
                valid[device_id] = info
            else:
                log.warning("ignoring invalid catalog entry %r from %s", device_id, child_id)
        return valid

    async def receive_catalog(self, child_id, message):
        """Apply a full catalog or a diff; return False if a resync is needed."""
        if message["type"] == "catalog":
            entries = self.valid_entries(message["devices"], child_id)
            self.advertisements[child_id] = entries
            self.child_catalog_seq[child_id] = message.get("seq")
        else:
            advertised = self.advertisements.get(child_id)
            last = self.child_catalog_seq.get(child_id)
            if advertised is None or last is None or message["seq"] != last + 1:
                return False
            patch = message.get("patch", {})
            if any(device_id not in advertised and device_id not in message.get("upsert", {})
                   for device_id in patch):
                return False
            for device_id in message.get("remove", []):
                advertised.pop(device_id, None)
            entries = self.valid_entries(message.get("upsert", {}), child_id)
            advertised.update(entries)
            for device_id, fields in patch.items():
                if not isinstance(fields, dict):
                    return False
                updated = {**advertised[device_id], **fields}
                if not protocol.valid_catalog_entry(updated):
                    return False
                advertised[device_id] = updated
            self.child_catalog_seq[child_id] = message["seq"]
        await self.update_state()
        await self.notify_change()
        await self.publish_monitors()
        return True

    # ----- operations -----

    async def request(self, device_id, operation, parameters, timeout=None):
        instance = device_id.removeprefix(self.node_id + ":")
        device = self.devices.get(instance)
        if device and self.node_id and device_id == self.device_id(instance):
            plugin = registrations(self.config)[instance]
            result = await device.operate(operation, parameters)
            settings = getattr(device, "settings", None)
            if callable(settings) and self.devices.get(instance) is device:
                save_config({settings_key(plugin, instance): json.dumps(settings())})
            await self.publish_monitors()
            return result
        child_id = self.route(device_id)
        if child_id is None:
            raise ConnectionError("device disconnected")
        timeout = self.request_timeout if timeout is None else min(float(timeout), MAX_REQUEST_TIMEOUT)
        if not timeout > 0:
            raise asyncio.TimeoutError(f"no time left to reach {device_id}")
        request_id = uuid.uuid4().hex
        future = asyncio.get_running_loop().create_future()
        self.pending[request_id] = (future, child_id)
        try:
            await self.children[child_id].send_json(protocol.message(
                "request", self.child_versions.get(child_id, 1), request_id=request_id,
                device_id=device_id, operation=operation, parameters=parameters,
                timeout=timeout - min(HOP_MARGIN, timeout * 0.2)))
            try:
                return await asyncio.wait_for(future, timeout)
            except asyncio.TimeoutError:
                raise asyncio.TimeoutError(f"{device_id} did not reply within {timeout:g} s") from None
        finally:
            self.pending.pop(request_id, None)

    def reply(self, message, sender):
        """Resolve a pending request; only the child it was sent to may answer."""
        future, child_id = self.pending.get(message["request_id"], (None, None))
        if future and child_id == sender and not future.done():
            if "error" in message:
                error = asyncio.TimeoutError if message.get("error_kind") == "timeout" else ConnectionError
                future.set_exception(error(message["error"]))
            else:
                future.set_result(message.get("value"))

    def fail_pending(self, child_id):
        for future, target in list(self.pending.values()):
            if target == child_id and not future.done():
                future.set_exception(ConnectionError(f"node {child_id} disconnected"))

    async def handle_request(self, message, send, *, from_parent=False):
        response = {"request_id": message["request_id"]}
        try:
            if from_parent and not self.published(message["device_id"]):
                raise ConnectionError("device unavailable")
            response["value"] = await self.request(
                message["device_id"], message["operation"], message.get("parameters", {}),
                message.get("timeout"))
        except asyncio.TimeoutError as exc:
            response["error"] = str(exc) or "operation timed out"
            response["error_kind"] = "timeout"
        except (ConnectionError, ValueError) as exc:
            response["error"] = str(exc) or type(exc).__name__
        except Exception as exc:  # a failing plugin must not leave the caller waiting
            log.exception("operation %s on %s failed", message["operation"], message["device_id"])
            response["error"] = f"{type(exc).__name__}: {exc}"
        await send(response)


class TopologyError(Exception):
    """This node found itself among its own ancestors."""


node = Node()


UPSTREAM_RETRY = 2  # seconds between reconnection attempts
UPSTREAM_REFUSED_RETRY = 10  # after the parent refused this node (duplicate ID, loop)
WELCOME_TIMEOUT = 3  # a parent that predates versioning never sends welcome


def describe_close(error):
    close = getattr(error, "rcvd", None)
    return (close.code, close.reason) if close else (None, "")


async def upstream():
    while True:
        delay = UPSTREAM_RETRY
        try:
            async with websockets.connect(node.parent_ws, close_timeout=2) as connection:
                delay = await serve_parent(connection)
        except websockets.exceptions.ConnectionClosed as error:
            code, reason = describe_close(error)
            if code in (protocol.CLOSE_DUPLICATE, protocol.CLOSE_LOOP, protocol.CLOSE_INCOMPATIBLE,
                        protocol.CLOSE_INVALID_HELLO):
                node.upstream_error = {"code": code, "reason": reason or "refused by parent",
                                       "at": datetime.now(timezone.utc).isoformat()}
                log.error("parent refused %s (%s): %s", node.node_id, code, reason)
                delay = UPSTREAM_REFUSED_RETRY
                await node.notify_change()
        except TopologyError as error:
            node.upstream_error = {"code": protocol.CLOSE_LOOP, "reason": str(error),
                                   "at": datetime.now(timezone.utc).isoformat()}
            log.error("%s", error)
            delay = UPSTREAM_REFUSED_RETRY
        except OSError:
            pass
        finally:
            node.parent = None
            node.parent_version = 1
            node.parent_features = ()
            with suppress(TopologyError):
                await node.set_ancestors([])
        await asyncio.sleep(delay)


async def serve_parent(connection):
    """Talk to the parent over one connection; return the delay before reconnecting."""
    hello = protocol.encode("hello", node_id=node.node_id, subtree=sorted(node.subtree()),
                            features=list(protocol.FEATURES))
    await connection.send(hello)
    first = None
    version, ancestors, features = 1, None, ()
    try:
        raw = await asyncio.wait_for(connection.recv(), WELCOME_TIMEOUT)
        message = protocol.decode(raw)
        if message["type"] == "welcome":
            version = protocol.negotiate(message.get("v", 1)) or 1
            ancestors = message.get("path", [message["node_id"]])
            features = message.get("features", ())
        else:
            first = message
    except asyncio.TimeoutError:
        pass
    except ProtocolError as error:
        log.warning("invalid first message from parent: %s", error)
    node.parent = connection
    node.parent_version = version
    node.parent_features = features
    node.upstream_error = None
    if ancestors is not None:
        await node.set_ancestors(ancestors)
    await node.update_state()
    await node.send_parent("state", value=node.state)
    resync = asyncio.Event()

    async def advertise():
        previous = None  # catalog metadata the parent holds
        subtree = None
        seq = 0
        revision = -1
        while True:
            if resync.is_set():
                resync.clear()
                previous = None
            catalog = {key: info for key, info in node.catalog().items() if node.published(key)}
            if protocol.FEATURE_READ_TIMES not in features:
                # An older node would keep the times and pass them on when they no longer fit the values.
                catalog = {key: {name: value for name, value in info.items() if name != "read_at"}
                           for key, info in catalog.items()}
            metadata = protocol.catalog_metadata(catalog)
            if previous is None or version < 2:
                if metadata != previous:
                    seq += 1
                    await node.send_parent("catalog", devices=catalog, seq=seq)
            elif metadata != previous:
                upsert, patch, remove = protocol.catalog_diff(previous, catalog)
                seq += 1
                await node.send_parent("catalog_delta", seq=seq, upsert=upsert, patch=patch, remove=remove)
            previous = metadata
            current = sorted(node.subtree())
            if version >= 2 and current != subtree:
                await node.send_parent("topology", subtree=current)
                subtree = current
            revision = node.revision
            async with node.changed:
                await node.changed.wait_for(lambda: node.revision != revision or resync.is_set())

    task = asyncio.create_task(advertise())
    requests = set()

    async def handle(message):
        kind = message["type"]
        if kind == "request":
            job = asyncio.create_task(node.handle_request(
                message, lambda reply: node.send_parent("reply", **reply), from_parent=True))
            requests.add(job)
            job.add_done_callback(requests.discard)
        elif kind == "catalog_resync":
            resync.set()
            await node.notify_change()
        elif kind == "ancestry":
            await node.set_ancestors(message["path"])
        elif kind == "conflict":
            await node.resolve_conflict(message["node_ids"], message.get("reason", ""))
        # Parents never answer requests from children; other types are ignored.

    try:
        if first is not None:
            await handle(first)
        async for raw in connection:
            try:
                message = protocol.decode(raw)
            except ProtocolError as error:
                log.warning("ignoring message from parent: %s", error)
                continue
            await handle(message)
            if task.done():
                task.result()  # surface errors from the advertiser
    finally:
        task.cancel()
        for job in requests:
            job.cancel()
        with suppress(asyncio.CancelledError, websockets.exceptions.ConnectionClosed):
            await task
    return UPSTREAM_RETRY


@asynccontextmanager
async def lifespan(app):
    async def tick():
        while True:
            await node.publish_monitors()
            node.summary.observe(node)
            await node.record_trends()
            await node.record_values()
            await asyncio.sleep(1)
    tasks = [asyncio.create_task(tick())]
    await node.update_state()
    app.state.upstream_task = asyncio.create_task(upstream()) if node.node_id and node.parent_ws else None
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        if app.state.upstream_task:
            app.state.upstream_task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task
        if app.state.upstream_task:
            with suppress(asyncio.CancelledError):
                await app.state.upstream_task
        await node.close_devices()
        await asyncio.to_thread(node.trends.finish)
        if node.value_history:
            await asyncio.to_thread(node.value_history.close)


app = FastAPI(title="Metis", version=METIS_VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    page = (ROOT / "static/index.html").read_text(encoding="utf-8")
    return HTMLResponse(page.replace("__METIS_VERSION__", METIS_VERSION))


@app.get("/summary")
@app.get("/summary/{page_id}")
async def summary_page(page_id: str = ""):
    return FileResponse(ROOT / "static/summary.html")


@app.get("/api/summary")
async def get_summary(page: str = ""):
    """One page of the summary; the first page when none is named."""
    pages = node.summary_layout.pages
    shown = next((item for item in pages if item.id == page), None) if page else pages[0]
    if shown is None:
        raise HTTPException(404, "このページはありません")
    return {**node.summary.payload(node, shown.cards), "page": {"id": shown.id, "name": shown.name},
            "pages": [{"id": item.id, "name": item.name} for item in pages]}


@app.get("/api/readings")
async def get_readings(channels: bool = False):
    """Every number that a graph or a formula can use, by device; with channels also by their names, for graphs."""
    catalog = node.catalog()
    readings = Readings(catalog)
    names = node.summary.channel_choices(node, readings) if channels else []
    first = [{"device_id": "channel", "plugin_id": None, "connected": True, "readings": names}] if names else []
    return first + [{"device_id": device_id, "plugin_id": info["plugin"].get("plugin_id"), "connected": info["connected"],
             "readings": [{"key": key, "label": label, "unit": unit, "value": value}
                          for key, (label, unit, value) in found.items()]}
            for device_id, info in catalog.items() if (found := readings.of(device_id))]


@app.get("/api/trends")
async def get_trends(series: list[str] = Query(max_length=MAX_SERIES), span: int = Query(3600, ge=60, le=KEEP),
                     start: float | None = Query(None, ge=0, le=1e11), end: float | None = Query(None, ge=0, le=1e11)):
    """Points [time, mean, low, high] of readings, with null where values are missing.

    The latest ones, or with start and end (seconds since the epoch) those of a chosen time.
    complete is false while older values are still being taken from the monitor history: ask again.
    """
    now, history = time(), node.value_history
    parts = {name: [(start, end, f"{device_id}/{key}") for start, end, device_id, key
                    in sources(name, history.names.channels if history else {})] for name in series}
    names = {part[2] for found in parts.values() for part in found}
    recent = node.trends.snapshot(names)
    chosen = start is not None or end is not None
    if chosen and (start is None or end is None or not 1 <= end - start <= LONGEST):
        raise HTTPException(422, "期間は 1 秒から 366 日までで、開始と終了の両方を指定してください")

    def look():
        return {"now": end, "span": end - start, "complete": True, "series": {
            name: node.trends.window(history, found, start, end, now) if history else
            node.trends.points(found, recent, end - start, now, end) for name, found in parts.items()}}
    if chosen:
        try:
            return await asyncio.to_thread(look)
        except DatabaseError as error:
            log.warning("could not read the monitor history for a graph: %s", error)
            raise HTTPException(503, "監視履歴を読めません") from None

    def read():
        complete = node.trends.fill(history, sorted(names), now - span, now) if history else True
        return {"now": now, "span": span, "complete": complete,
                "series": {name: node.trends.points(found, recent, span, now) for name, found in parts.items()}}
    return await asyncio.to_thread(read)


@app.get("/api/summary/layout")
async def get_summary_layout():
    return node.summary_layout


class SummaryPreview(BaseModel):
    cards: list[summary_layout.CardLayout] | None = None


@app.post("/api/summary/preview")
async def preview_summary(draft: SummaryPreview):
    """Cards of an unsaved page, with the choices the editor offers. Stores nothing."""
    return node.summary.payload(node, draft.cards, editing=True)


@app.put("/api/summary/layout")
async def put_summary_layout(layout: summary_layout.Layout, http: Request):
    before = {page.id: page for page in node.summary_layout.pages}
    try:
        node.summary_layout = summary_layout.save(layout, node.summary_layout)
    except summary_layout.LayoutConflict as error:
        raise HTTPException(409, str(error)) from None
    changed = [page.name for page in layout.pages if before.get(page.id) != page]
    removed = [page.name for key, page in before.items() if key not in {item.id for item in layout.pages}]
    await asyncio.to_thread(
        operation_log.record, "request", f"{node.node_id}:summary", "save_summary_layout",
        {"changed_pages": changed, "removed_pages": removed},
        operator=unquote(http.headers.get("x-metis-operator", ""))[:100].strip(),
        client=http.client.host if http.client else "")
    return node.summary_layout


@app.get("/setup")
async def setup_page():
    return FileResponse(ROOT / "static/setup.html")


@app.get("/api/config")
async def get_config():
    return public_config(node.config)


@app.put("/api/config")
async def put_config(values: Configuration):
    changed = validate_config(values, node.config)
    value_history = node.value_history
    if any(changed[key] != node.config[key] for key in ("monitor_db", "history_import")):
        try:
            value_history = await asyncio.to_thread(
                open_history, changed["monitor_db"], changed["history_import"]) if changed["monitor_db"] else None
        except (sqlite3.Error, OSError, ValueError) as error:
            raise HTTPException(422, f"監視履歴の保存先を開けません: {error}") from None
        except ImportError:
            raise HTTPException(422, "PostgreSQL に書くには psycopg が必要です: pip install -r requirements.txt") from None
        if value_history:
            try:
                await asyncio.to_thread(value_history.store.check)
            except value_history.store.database.errors as error:
                raise HTTPException(422, f"監視履歴の保存先を開けません: {error}") from None
    if value_history is not node.value_history and node.value_history:
        old, node.value_history = node.value_history, None
        await asyncio.to_thread(old.close)
    before, after = registrations(node.config), registrations(changed)
    registration_changed = before != after
    connection_changed = any(changed[key] != node.config[key] for key in ("node_id", "parent_ws"))
    timing_changed = any(changed[key] != node.config[key] for key in ("monitor_mode", "monitor_interval", "monitor_db", "history_import"))
    def apply_monitor_config():
        programs.configured_dirs = changed["allowed_program_dirs"]
        node.request_timeout = float(changed["request_timeout"])
        node.value_history = value_history
        node.sample_mode = changed["monitor_mode"]
        node.sample_interval = float(changed["monitor_interval"])
        if timing_changed:
            node.values_observed = node.values_flushed = float("-inf")

    if not connection_changed and not registration_changed:
        save_config(changed)
        node.config = changed
        apply_monitor_config()
        await node.notify_change()
        return public_config(changed)

    retained = {key: device for key, device in node.devices.items() if before[key] == after.get(key)}
    removed = {key: device for key, device in node.devices.items() if key not in retained}
    devices = {key: retained[key] if key in retained else make_device(plugin, key)
               for key, plugin in after.items()}
    if changed["node_id"] != node.node_id:
        for child in list(node.children.values()):
            await child.close(code=1012)
    previous_task = app.state.upstream_task
    if connection_changed and previous_task:
        previous_task.cancel()
        with suppress(asyncio.CancelledError):
            await previous_task
    save_config(changed)
    node.config = changed
    apply_monitor_config()
    node.node_id = changed["node_id"]
    node.parent_ws = changed["parent_ws"]
    node.devices = devices
    node.bind_plugin_services(devices)
    node.latest = {key: node.latest[key] if key in retained else device.monitors()
                   for key, device in devices.items()}
    node.read_at = {key: node.read_at[key] if key in retained else node.read_times(device)
                    for key, device in devices.items()}
    await node.close_devices(removed)
    await node.update_state()
    await node.notify_change()
    if connection_changed:
        app.state.upstream_task = asyncio.create_task(upstream()) if node.parent_ws else None
    return public_config(changed)


@app.websocket("/ws/children")
async def child_connection(ws: WebSocket):
    await ws.accept()
    child_id = None
    jobs = set()
    try:
        try:
            hello = protocol.decode(await ws.receive_text())
        except ProtocolError:
            hello = {}
        child_id = hello.get("node_id") if hello.get("type") == "hello" else None
        version = protocol.negotiate(hello.get("v", 1)) if child_id else None
        if not node.node_id or not isinstance(child_id, str) or \
                not re.fullmatch(protocol.NODE_ID_PATTERN, child_id):
            child_id = None
            await ws.close(code=protocol.CLOSE_INVALID_HELLO)
            return
        if version is None:
            rejected_id, child_id = child_id, None
            await ws.close(code=protocol.CLOSE_INCOMPATIBLE,
                           reason=f"protocol {protocol.MIN_PROTOCOL_VERSION}-{protocol.PROTOCOL_VERSION} required")
            log.warning("refused %s: incompatible protocol %r", rejected_id, hello.get("v"))
            return
        announced = set(hello.get("subtree", ())) | {child_id}
        refusal = node.hello_conflict(child_id, announced)
        if refusal:
            code, reason = refusal
            node.record_conflict("loop" if code == protocol.CLOSE_LOOP else "duplicate",
                                 announced & (node.subtree() | set(node.ancestors)), child_id)
            child_id = None
            await ws.close(code=code, reason=reason[:120])
            return
        node.children[child_id] = ws
        node.child_versions[child_id] = version
        node.child_subtrees[child_id] = announced
        node.child_blocked[child_id] = set()
        node.child_catalog_seq.pop(child_id, None)
        node.child_states[child_id] = {"state": "unknown", "reason": "awaiting state",
                                       "changed_at": None, "connected": True}
        if version >= 2:
            await node.send_child(child_id, "welcome", node_id=node.node_id,
                                  path=[*node.ancestors, node.node_id], features=list(protocol.FEATURES))
        await node.update_state()
        await node.notify_change()
        while True:
            raw = await ws.receive_text()
            try:
                message = protocol.decode(raw)
            except ProtocolError as error:
                log.warning("ignoring message from %s: %s", child_id, error)
                continue
            kind = message["type"]
            if kind in ("catalog", "catalog_delta"):
                if not await node.receive_catalog(child_id, message):
                    log.warning("catalog from %s out of sync; requesting a full copy", child_id)
                    await node.send_child(child_id, "catalog_resync")
            elif kind == "topology":
                await node.update_child_subtree(child_id, message["subtree"])
            elif kind == "monitor":
                await node.receive_monitors(child_id, message)
            elif kind == "read_times":
                await node.receive_read_times(child_id, message)
            elif kind == "state":
                value = message["value"]
                if value.get("state") in STATES:
                    node.child_states[child_id] = {
                        "state": value["state"], "reason": str(value.get("reason", "")),
                        "changed_at": value.get("changed_at"), "connected": True}
                    await node.update_state()
                    await node.notify_change()
                    await node.publish_monitors()
            elif kind == "reply":
                node.reply(message, child_id)
            elif kind == "request":
                job = asyncio.create_task(node.handle_request(
                    message, lambda reply, child_id=child_id: node.send_child(child_id, "reply", **reply)))
                jobs.add(job)
                job.add_done_callback(jobs.discard)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        for job in jobs:
            job.cancel()
        if child_id and node.children.get(child_id) is ws:
            node.children.pop(child_id)
            node.fail_pending(child_id)
            node.child_subtrees.pop(child_id, None)
            node.child_blocked.pop(child_id, None)
            node.child_catalog_seq.pop(child_id, None)
            if child_id in node.refused:
                # A refused node never belonged here; do not remember its route.
                node.refused.discard(child_id)
                node.advertisements.pop(child_id, None)
                node.child_states.pop(child_id, None)
            else:
                for device_id, info in node.advertisements.get(child_id, {}).items():
                    node.clock_offsets.pop(device_id.split(":", 1)[0], None)
                    info["connected"] = False
                    info["state"] = "unknown"
                node.child_states[child_id] = {**node.child_states[child_id], "connected": False}
            await node.update_state()
            await node.notify_change()
            await node.publish_monitors()


@app.get("/api/states")
async def states():
    return node.states()


@app.get("/api/states/events")
async def state_events():
    async def stream():
        previous = None
        while not node.shutdown_event.is_set():
            payload = json.dumps(node.states())
            if payload != previous:
                yield f"data: {payload}\n\n"
                previous = payload
            revision = node.revision
            try:
                async with node.changed:
                    await asyncio.wait_for(node.changed.wait_for(
                        lambda: node.revision != revision or node.shutdown_event.is_set()), timeout=30)
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/devices")
async def devices():
    return [{"id": device_id, "connected": info["connected"], "state": info.get("state", "unknown"),
             "show_tab": node.config["tab_visibility"].get(device_id,
                 device_id.startswith(node.node_id + ":") or info["plugin"].get("show_remote_tab_by_default", True)),
             "operations_url": f"/api/devices/{device_id}/operations",
             "plugin": {**{key: value for key, value in info["plugin"].items() if key != "operations"},
                        "url": f"/plugins/{device_id}/{info['plugin']['entry']}?v={info['plugin']['revision']}"}}
            for device_id, info in node.catalog().items()]


@app.get("/plugins/{device_id}/{asset_name}")
async def plugin(device_id: str, asset_name: str):
    info = node.catalog().get(device_id)
    if info is None or asset_name not in info["assets"]:
        raise HTTPException(404)
    return Response(info["assets"][asset_name], media_type="text/javascript",
                    headers={"Cache-Control": "no-store"})


@app.get("/api/devices/{device_id}/operations", response_model=OperationCatalog)
async def list_operations(device_id: str):
    """List operations declared by a local or downstream device."""
    info = node.catalog().get(device_id)
    if info is None:
        raise HTTPException(404, "Unknown device")
    return {"device_id": device_id, "connected": info["connected"],
            "operations": info["plugin"].get("operations")}


@app.post("/api/devices/{device_id}/operations")
async def operate(device_id: str, request: Operation, http: Request):
    operator = (request.operator or http.headers.get("x-metis-operator", ""))[:100].strip()
    client = http.client.host if http.client else ""

    info = node.catalog().get(device_id) or {}
    declared = (info.get("plugin") or {}).get("operations") or {}
    schema = (declared.get(request.operation) or {}).get("parameters") if isinstance(declared, dict) else None

    async def log(outcome, detail):
        await asyncio.to_thread(operation_log.record, "request", device_id, request.operation, request.parameters,
                                operator=operator, client=client, outcome=outcome, detail=detail, schema=schema)
    try:
        result = await node.request(device_id, request.operation, request.parameters, request.timeout)
    except ValueError as exc:
        await log("rejected", str(exc))
        raise HTTPException(400, str(exc)) from None
    except asyncio.TimeoutError as exc:
        await log("timeout", str(exc))
        raise HTTPException(504, str(exc) or "operation timed out") from None
    except (ConnectionError, RuntimeError, WebSocketDisconnect) as exc:
        await log("unreachable", str(exc))
        raise HTTPException(503, str(exc)) from None
    except Exception as exc:
        await log("error", f"{type(exc).__name__}: {exc}")
        raise
    await log("ok", result)
    return result


@app.get("/api/operation-log")
async def get_operation_log(limit: int = 100, device_id: str | None = None, since: str | None = None):
    """Operations received by this node and actions of its device plugins, newest first."""
    return await asyncio.to_thread(operation_log.query, max(1, min(limit, 1000)), device_id, since)


@app.get("/api/devices/{device_id}/monitors/{monitor}/events")
async def events(device_id: str, monitor: str):
    device = node.catalog().get(device_id)
    if not device or monitor not in device["monitors"]:
        raise HTTPException(404)

    async def stream():
        previous = None
        while True:
            if node.shutdown_event.is_set():
                break
            device = node.catalog().get(device_id)
            payload = {"connected": bool(device and device["connected"])}
            if device and monitor in device["monitors"]:
                payload.update(device["monitors"][monitor])
            encoded = json.dumps(payload)
            if encoded != previous:
                yield f"data: {encoded}\n\n"
                previous = encoded
            else:
                yield ": heartbeat\n\n"
            revision = node.revision
            try:
                async with node.changed:
                    await asyncio.wait_for(node.changed.wait_for(
                        lambda: node.revision != revision or node.shutdown_event.is_set()), timeout=30)
            except asyncio.TimeoutError:
                pass
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
