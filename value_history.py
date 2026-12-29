"""Every monitor value of every device this node can see, kept in the monitor history file.

Nothing is chosen by plugin or by item: whatever a device puts in monitors() is taken apart into
items ("amaneq/channels/35/rate") and an item is written when its value changes. NULL marks the
moment an item disappeared, for example because its device was disconnected. An item without a new
row kept its value, as long as this node was recording: value_session holds those periods.

channel_assignment names a channel of an experiment and says which items it stands for since when, so
that a name can be followed (view channel_log) after a module was replaced.

observe() is called on the event loop and only queues; flush() does the work in a thread.
"""
import json
import logging
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from threading import Lock
from time import time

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
CREATE TABLE IF NOT EXISTS channel_assignment (
    experiment_id TEXT NOT NULL, logical_channel TEXT NOT NULL, device_id TEXT NOT NULL, item TEXT NOT NULL,
    from_ms INTEGER NOT NULL, until_ms INTEGER, CHECK (until_ms IS NULL OR until_ms > from_ms),
    PRIMARY KEY (experiment_id, logical_channel, from_ms)
);
-- part is the rest of the item's name when the channel stands for a group of items ("" otherwise).
-- The value a channel already had when its assignment began is shown at that moment.
CREATE VIEW IF NOT EXISTS channel_log AS
    SELECT a.experiment_id, a.logical_channel, substr(s.item, length(a.item) + 2) AS part,
        max(h.at_ms, a.from_ms) AS at_ms,
        strftime('%Y-%m-%dT%H:%M:%fZ', max(h.at_ms, a.from_ms) / 1000.0, 'unixepoch') AS at,
        h.value, s.device_id, s.item
    FROM channel_assignment a
    JOIN value_series s ON s.device_id = a.device_id
        AND (s.item = a.item OR (s.item > a.item || '/' AND s.item < a.item || '0'))
    JOIN value_history h ON h.series = s.series AND (a.until_ms IS NULL OR h.at_ms < a.until_ms)
        AND h.at_ms >= coalesce((SELECT max(at_ms) FROM value_history WHERE series = s.series AND at_ms BETWEEN
            (SELECT max(started_ms) FROM value_session WHERE a.from_ms BETWEEN started_ms AND until_ms)
            AND a.from_ms), a.from_ms);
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


def iso(at_ms):
    return None if at_ms is None else datetime.fromtimestamp(at_ms / 1000, timezone.utc).isoformat()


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
        self.channels = self.read_channels()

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

    # ----- names of an experiment's channels -----

    def read_channels(self):
        """{(experiment, channel): [(from, until or None, device, item)]}, times in seconds."""
        channels = {}
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            for experiment, logical, device, item, start, end in db.execute("""SELECT experiment_id, logical_channel,
                    device_id, item, from_ms, until_ms FROM channel_assignment ORDER BY from_ms"""):
                channels.setdefault((experiment, logical), []).append(
                    (start / 1000, None if end is None else end / 1000, device, item))
        return channels

    def assignments(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            devices = [row[0] for row in db.execute("SELECT DISTINCT device_id FROM value_series ORDER BY 1")]
            rows = db.execute("""SELECT experiment_id, logical_channel, device_id, item, from_ms, until_ms
                FROM channel_assignment ORDER BY experiment_id, logical_channel, from_ms""").fetchall()
        return {"devices": devices, "assignments": [
            {"experiment_id": experiment, "logical_channel": logical, "device_id": device, "item": item,
             "valid_from": iso(start), "valid_until": iso(end)}
            for experiment, logical, device, item, start, end in rows]}

    def items(self, device_id):
        """What a channel can stand for: single items, and the groups they are in."""
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            items = {row[0] for row in db.execute("SELECT item FROM value_series WHERE device_id = ?", (device_id,))}
        groups = {item[:at] for item in items for at, letter in enumerate(item) if letter == "/"}
        return {"groups": sorted(groups - items), "items": sorted(items)}

    def assign(self, experiment, logical, device_id, item, starts_at):
        """The channel stands for item from now on; its previous assignment ends then."""
        start = round(starts_at.timestamp() * 1000)
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM value_series WHERE device_id = ? AND (item = ? OR (item > ? AND item < ?))",
                              (device_id, item, item + "/", item + "0")).fetchone():
                raise ValueError("監視履歴に保存されている機器と項目を指定してください")
            previous = db.execute("""SELECT from_ms, until_ms FROM channel_assignment
                WHERE experiment_id = ? AND logical_channel = ? ORDER BY from_ms DESC LIMIT 1""",
                (experiment, logical)).fetchone()
            if previous:
                old_start, old_end = previous
                if start <= old_start or old_end is not None and start < old_end:
                    raise ValueError("開始日時は既存の割り当て期間と重ならない日時にしてください")
                if old_end is None:
                    db.execute("""UPDATE channel_assignment SET until_ms = ?
                        WHERE experiment_id = ? AND logical_channel = ? AND from_ms = ?""",
                        (start, experiment, logical, old_start))
            db.execute("INSERT INTO channel_assignment VALUES (?, ?, ?, ?, ?, NULL)",
                       (experiment, logical, device_id, item, start))
        self.channels = self.read_channels()

    def move_start(self, experiment, logical, starts_at, new_start):
        """Correct when an assignment began. The one before it, if it ended there, ends at the new time."""
        old, new = round(starts_at.timestamp() * 1000), round(new_start.timestamp() * 1000)
        current = "experiment_id = ? AND logical_channel = ? AND from_ms = ?"
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            found = db.execute(f"SELECT until_ms FROM channel_assignment WHERE {current}",
                               (experiment, logical, old)).fetchone()
            if not found:
                raise ValueError("この対応は見つかりません。「機器と対応を更新」を押してください")
            if found[0] is not None and new >= found[0]:
                raise ValueError("開始日時は、この対応の終了より前にしてください")
            before = db.execute("""SELECT from_ms, until_ms FROM channel_assignment
                WHERE experiment_id = ? AND logical_channel = ? AND from_ms < ? ORDER BY from_ms DESC LIMIT 1""",
                (experiment, logical, old)).fetchone()
            if before:
                start, end = before
                if new <= start:
                    raise ValueError("開始日時は、１つ前の対応の開始より後にしてください")
                if end == old or end > new:
                    db.execute(f"UPDATE channel_assignment SET until_ms = ? WHERE {current}",
                               (new, experiment, logical, start))
            db.execute(f"UPDATE channel_assignment SET from_ms = ? WHERE {current}", (new, experiment, logical, old))
        self.channels = self.read_channels()
