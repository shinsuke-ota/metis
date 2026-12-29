"""Every monitor value of every device this node can see, kept in the monitor history file.

Nothing is chosen by plugin or by item: whatever a device puts in monitors() is taken apart into
items ("amaneq/channels/35/rate") and an item is written when its value changes. NULL marks the
moment an item disappeared, for example because its device was disconnected. An item without a new
row kept its value, as long as this node was recording: value_session holds those periods.

Names for the items, which stay the same when a module is replaced, are in channel_names.py.

observe() is called on the event loop and only queues; flush() does the work in a thread.
"""
import json
import logging
import math
import sqlite3
from contextlib import closing
from threading import Lock
from time import time

from channel_names import ChannelNames
from operation_log import redact

LOG = logging.getLogger(__name__)
MAX_WAITING = 200_000  # rows kept while the file cannot be written
IDENTITIES = (("id",), ("device_id",), ("channel",), ("instance",), ("service",), ("name",), ("line", "address"))
SCHEMA = """
CREATE TABLE IF NOT EXISTS value_series (
    series INTEGER PRIMARY KEY, device_id TEXT NOT NULL, item TEXT NOT NULL, UNIQUE (device_id, item)
);
CREATE TABLE IF NOT EXISTS value_history (
    series INTEGER NOT NULL REFERENCES value_series, at_ms INTEGER NOT NULL, value,
    PRIMARY KEY (series, at_ms)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS value_session (started_ms INTEGER PRIMARY KEY, until_ms INTEGER NOT NULL);
CREATE VIEW IF NOT EXISTS value_log AS
    SELECT device_id, item, at_ms, strftime('%Y-%m-%dT%H:%M:%fZ', at_ms / 1000.0, 'unixepoch') AS at, value
    FROM value_history JOIN value_series USING (series);
"""


def list_names(entries):
    """Stable names for the entries of a list, or None when it has to be kept as one value.

    The position will not do: a channel would change its name when one before it goes away.
    """
    if not entries or not all(isinstance(entry, dict) for entry in entries):
        return None
    for keys in IDENTITIES:
        if all(type(entry.get(key)) in (str, int) for entry in entries for key in keys):
            names = [":".join(str(entry[key]) for key in keys) for entry in entries]
            return names if len(set(names)) == len(names) else None
    return None


def item_name(part):
    """One name as it is written between the slashes of an item."""
    return part.replace("%", "%25").replace("/", "%2F")


def item_part(name):
    return name.replace("%2F", "/").replace("%25", "%")


def flatten(value, path="", found=None):
    """{item: number, text or None}. Lists without a stable name per entry become JSON text."""
    found = {} if found is None else found
    if isinstance(value, list):
        names = list_names(value)
        entries = zip(names, value) if names else None
    else:
        entries = value.items() if isinstance(value, dict) and value else None
    if entries is not None:
        for name, entry in entries:
            part = item_name(str(name))
            item = f"{path}/{part}" if path else part
            flatten(entry, item, found)
    elif isinstance(value, bool):
        found[path] = int(value)
    elif isinstance(value, float):
        found[path] = value if math.isfinite(value) else None
    elif isinstance(value, int):
        found[path] = value if -2**63 <= value < 2**63 else str(value)
    elif value is None or isinstance(value, str):
        found[path] = value
    else:
        found[path] = json.dumps(value, ensure_ascii=False, default=str)
    return found


def snapshot(values):
    """A copy that stays as it is when a plugin goes on changing its own dicts and lists."""
    if isinstance(values, dict):
        return {key: snapshot(value) if isinstance(value, (dict, list)) else value for key, value in values.items()}
    if isinstance(values, list):
        return [snapshot(value) if isinstance(value, (dict, list)) else value for value in values]
    return values


class ValueHistory:
    def __init__(self, path):
        self.path = path
        self.queued = {}  # (device, part) -> what was last handed over
        self.waiting = []  # observations not yet taken apart
        self.last = {}  # (device, part) -> {item: value} as last written
        self.rows = {}  # (device, item, at) -> value, not yet written
        self.series = {}
        self.session = None
        self.until = None  # how far the file goes, in ms
        self.lock = Lock()
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(SCHEMA)
            self.until = db.execute("SELECT max(until_ms) FROM value_session").fetchone()[0]
        self.names = ChannelNames(path)

    def observe(self, device_id, values, part="monitors", now=None):
        """values: a dict, or None when the device can no longer be seen."""
        key = device_id, part
        if values is None:
            if self.queued.pop(key, None) is None:
                return
        elif key in self.queued and self.queued[key] == values:
            return
        else:
            values = self.queued[key] = snapshot(values)
        self.waiting.append((key, values, int((time() if now is None else now) * 1000)))

    def observe_catalog(self, catalog, now=None):
        """All devices as they are now, which also shows the ones that have gone."""
        now = time() if now is None else now
        seen = {device_id for device_id, info in catalog.items() if info.get("connected")}
        for device_id in seen:
            info = catalog[device_id]
            self.observe(device_id, info.get("monitors") or {}, now=now)
            self.observe(device_id, {"state": info.get("state")}, "state", now)
        for device_id, part in list(self.queued):
            if device_id not in seen:
                self.observe(device_id, None, part, now)

    def flush(self, now=None):
        """Write what has changed. Blocking: run it in a thread."""
        with self.lock:
            now_ms = int((time() if now is None else now) * 1000)
            waiting, self.waiting = self.waiting, []
            for key, values, at in waiting:
                if self.session is None:
                    self.session = at
                try:
                    current = {} if values is None else flatten(redact(values))
                except Exception:  # one odd plugin must not stop the others from being recorded
                    LOG.exception("Could not take the values of %s apart", key[0])
                    continue
                before = self.last.get(key, {})
                for item, value in current.items():
                    if before.get(item) != value:
                        self.rows[key[0], item, at] = value
                for item in before.keys() - current.keys():
                    self.rows[key[0], item, at] = None
                self.last[key] = {item: value for item, value in current.items() if value is not None}
            if self.session is None:
                return
            try:
                self.write(max(now_ms, self.session))
            except sqlite3.Error:
                LOG.exception("Could not save monitor values to %s", self.path)
                self.series = {}  # some may have been rolled back
                if len(self.rows) > MAX_WAITING:
                    # Start over with all values once writing works again; the gap shows in value_session.
                    LOG.error("Dropping %d unsaved monitor values", len(self.rows))
                    self.rows, self.last, self.queued, self.session = {}, {}, {}, None

    def write(self, until):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for device_id, item, _ in self.rows:
                if (device_id, item) not in self.series:
                    db.execute("INSERT OR IGNORE INTO value_series (device_id, item) VALUES (?, ?)", (device_id, item))
                    self.series[device_id, item] = db.execute(
                        "SELECT series FROM value_series WHERE device_id = ? AND item = ?", (device_id, item)).fetchone()[0]
            db.executemany("INSERT OR REPLACE INTO value_history (series, at_ms, value) VALUES (?, ?, ?)",
                           sorted(((self.series[device_id, item], at, value)
                                   for (device_id, item, at), value in self.rows.items()), key=lambda row: row[:2]))
            db.execute("""INSERT INTO value_session (started_ms, until_ms) VALUES (?, ?)
                ON CONFLICT (started_ms) DO UPDATE SET until_ms = excluded.until_ms""", (self.session, until))
        self.rows, self.until = {}, until

    # ----- the past of single values -----

    def past(self, device_id, items, start, end):
        """[(from, until, {item: value})] of the items and what is below them, in seconds and in order.

        Times without a record are left out, and so is everything when none of the items is known.
        """
        start, end = round(start * 1000), round(end * 1000)
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            names = {}
            for item in items:
                names.update(db.execute("""SELECT series, item FROM value_series
                    WHERE device_id = ? AND (item = ? OR (item > ? AND item < ?))""",
                    (device_id, item, item + "/", item + "0")))
            sessions = db.execute("""SELECT started_ms, until_ms FROM value_session
                WHERE started_ms < ? AND until_ms > ? ORDER BY started_ms""", (end, start)).fetchall() if names else []
            found = []
            for started, until in sessions:
                since, until = max(start, started), min(end, until)
                changes = []
                for series, item in names.items():
                    first = db.execute("""SELECT max(at_ms) FROM value_history
                        WHERE series = ? AND at_ms BETWEEN ? AND ?""", (series, started, since)).fetchone()[0]
                    changes += [(max(at, since), item, value) for at, value in db.execute(
                        "SELECT at_ms, value FROM value_history WHERE series = ? AND at_ms >= ? AND at_ms < ?",
                        (series, since if first is None else first, until))]
                changes.sort(key=lambda change: change[0])
                values = {}
                for index, (at, item, value) in enumerate(changes):
                    if value is None:
                        values.pop(item, None)
                    else:
                        values[item] = value
                    after = changes[index + 1][0] if index + 1 < len(changes) else until
                    if after > at and values:
                        found.append((at / 1000, after / 1000, dict(values)))
        return found
