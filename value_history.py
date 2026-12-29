"""Every monitor value of every device this node can see, kept in the monitor history file.

Nothing is chosen by plugin or by item: whatever a device puts in monitors() is taken apart into
items ("amaneq/channels/35/rate") and an item is written when its value changes. NULL marks the
moment an item disappeared, for example because its device was disconnected. An item without a new
row kept its value, as long as the device was being read: read_period holds those periods, for each
group of items that are read together. Times are those of the reading, given by the node that has the
device, and are not changed on the way. Values of older nodes come without: those get the time they
arrived, and value_session, the periods in which this node was recording, has to do for them.

A plugin can say what kind an item is (BaseDevice.history_kinds): "off" keeps it out of the history.
With a HistoryStore the values also go to its tables, where every reading of a number has a row of its
own (kind "series") and other values one per change. The tables here are to go once graphs and
channel names read those.

Names for the items, which stay the same when a module is replaced, are in channel_names.py.

observe() is called on the event loop and only queues; flush() does the work in a thread.
"""
import json
import logging
import math
import sqlite3
from contextlib import closing
from functools import lru_cache
from threading import Lock
from time import time

from channel_names import ChannelNames
from history_store import Batch
from operation_log import redact

LOG = logging.getLogger(__name__)
MAX_WAITING = 200_000  # rows kept while the file cannot be written
SHORTEST_GAP = 10_000  # ms without a reading before a period ends, or three times the usual interval
UNKNOWN_GAP = 180_000  # the same while the usual interval is not known yet; AMANEQ may be read once a minute
SAME = object()  # observed again without a change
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
CREATE TABLE IF NOT EXISTS read_period (
    device_id TEXT NOT NULL, read_group TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER NOT NULL,
    interval_ms INTEGER,
    PRIMARY KEY (device_id, read_group, from_ms)
) WITHOUT ROWID;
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


def flatten(value, path="", found=None, switches=None):
    """{item: number, text or None}. Lists without a stable name per entry become JSON text.

    switches: a set that gets the items that are true or false, which are kept as 1 or 0.
    """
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
            flatten(entry, item, found, switches)
    elif isinstance(value, bool):
        found[path] = int(value)
        if switches is not None:
            switches.add(path)
    elif isinstance(value, float):
        found[path] = value if math.isfinite(value) else None
    elif isinstance(value, int):
        found[path] = value if -2**63 <= value < 2**63 else str(value)
    elif value is None or isinstance(value, str):
        # Half a surrogate pair, which JSON can carry, cannot be written to any database.
        found[path] = value if value is None or value.isascii() else value.encode("utf-8", "replace").decode()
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


@lru_cache(maxsize=2**17)
def group_of(item, groups):
    """The group an item is read with: the longest name it is or is below. "" has all the others."""
    return max((group for group in groups if not group or item == group or item.startswith(group + "/")),
               key=len, default=None)


def kind_of(item, kinds):
    """What a plugin says about an item: "series", "change", "off" or None.

    The longest path that fits counts, and * stands for any one name, after the name itself. "off" always counts.
    """
    names, best, found = item.split("/"), (0, 0), None
    for path, kind in kinds.items():
        parts = path.split("/")
        if len(parts) <= len(names) and all(part in ("*", name) for part, name in zip(parts, names)):
            if kind == "off":
                return kind
            fit = len(parts), -parts.count("*")
            if fit > best:
                best, found = fit, kind
    return found


def reading_of(value, kind, switch):
    """The number to write at every reading, or None for a value that is written when it changes."""
    if value is None or kind == "change" or kind is None and (switch or isinstance(value, str)):
        return None
    try:
        number = float(value)  # devices that send numbers as text: only if the plugin says "series"
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def longest_wait(usual):
    """ms without a reading after which a group with this usual interval is no longer being read."""
    return UNKNOWN_GAP if usual is None else max(SHORTEST_GAP, 3 * usual)


class Reading:
    """The period a group of items is being read in."""

    def __init__(self, at, usual=None):
        self.start = self.until = at
        self.usual = usual  # ms between readings
        self.closed = False


class ValueHistory:
    def __init__(self, path, store=None):
        self.path = path
        self.store = store  # a HistoryStore that gets the values as well
        self.batch = Batch()
        self.kinds = {}  # (device, part) -> {path: kind} as its plugin gave them
        self.known_kinds = {}  # device -> ({path: kind}, {item: kind} looked up already)
        self.switches = {}  # (device, part) -> items that are true or false
        self.numbers = {}  # (device, part) -> {item: number} written at every reading
        self.queued = {}  # (device, part) -> what was last handed over
        self.waiting = []  # observations not yet taken apart
        self.last = {}  # (device, part) -> {item: value} as last written
        self.rows = {}  # (device, item, at) -> value, not yet written
        self.series = {}
        self.times = {}  # (device, part) -> read_at last handed over
        self.groups = {}  # device -> its groups of items, when its node gave the times
        self.readings = {}  # (device, group) -> Reading
        self.written = {}  # (device, part, group) -> time of the last row
        self.periods = {}  # (device, group, from) -> (until, interval), not yet written
        self.session = None
        self.saved_session = None  # its start as it is in the file
        self.floor = 0  # the earliest it may start, in ms
        self.until = None  # how far the file goes, in ms
        self.lock = Lock()
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(SCHEMA)
            self.until = db.execute("SELECT max(until_ms) FROM value_session").fetchone()[0]
        self.names = ChannelNames(path)

    def observe(self, device_id, values, part="monitors", now=None, read_at=None, kinds=None):
        """values: a dict, or None when the device can no longer be seen.

        read_at: {group of items: when it was read, in ms}, as the device's node gave it, or None.
        kinds: {path: kind of its items}, see kind_of().
        """
        key = device_id, part
        kinds = kinds or {}
        if values is None:
            if self.queued.pop(key, None) is None:
                return
        elif key in self.queued and self.queued[key] == values and self.kinds.get(key, {}) == kinds:
            if not read_at or part != "monitors" or self.times.get(key) == read_at:
                return
            values = SAME
        else:
            values = self.queued[key] = snapshot(values)
        self.times[key], self.kinds[key] = read_at, kinds
        self.waiting.append((key, values, int((time() if now is None else now) * 1000), read_at, kinds))

    def observe_catalog(self, catalog, now=None):
        """All devices as they are now, which also shows the ones that have gone."""
        now = time() if now is None else now
        seen = {device_id for device_id, info in catalog.items() if info.get("connected")}
        for device_id in seen:
            info = catalog[device_id]
            read_at, kinds = info.get("read_at"), info.get("history_kinds")
            self.observe(device_id, info.get("monitors") or {}, now=now, read_at=read_at, kinds=kinds)
            self.observe(device_id, {"state": info.get("state")}, "state", now, read_at)
        for device_id, part in list(self.queued):
            if device_id not in seen:
                self.observe(device_id, None, part, now)

    def flush(self, now=None):
        """Write what has changed. Blocking: run it in a thread."""
        with self.lock:
            now_ms = int((time() if now is None else now) * 1000)
            waiting, self.waiting = self.waiting, []
            for key, values, seen, read_at, kinds in waiting:
                if self.session is None:
                    self.session = seen
                    self.floor = max(seen - UNKNOWN_GAP, 0 if self.until is None else min(self.until + 1, seen))
                switches = set()
                try:
                    current = {} if values is None or values is SAME else flatten(redact(values), switches=switches)
                except Exception:  # one odd plugin must not stop the others from being recorded
                    LOG.exception("Could not take the values of %s apart", key[0])
                    continue
                if values is None:
                    self.leave(key, seen)
                    continue
                started, advanced = self.read(key[0], read_at)
                renewed = False  # whether items may have become another kind
                before = self.last.get(key, {})
                if key[1] == "monitors" and values is not SAME:
                    renewed = self.known_kinds.get(key[0], (None,))[0] != kinds
                    if renewed:
                        self.known_kinds[key[0]] = kinds, {}
                        self.numbers.pop(key, None)
                    current = {item: value for item, value in current.items() if self.kind(key, item) != "off"}
                if started:
                    self.repeat(key[0], started, seen, but=None if values is SAME else key[1])
                if self.store:
                    self.read_again(key[0], advanced, current if values is not SAME and key[1] == "monitors" else {})
                if values is SAME:
                    continue
                groups = self.groups[key[0]]
                changed = {item: value for item, value in current.items()
                           if before.get(item) != value
                           or value is not None and (renewed or group_of(item, groups) in started)}
                changed.update(dict.fromkeys(before.keys() - current.keys()))
                self.switches[key] = switches
                self.put(key, changed, seen)
                self.last[key] = {item: value for item, value in current.items() if value is not None}
            if self.store:
                self.store.add(self.batch)
                self.batch = Batch()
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
                    self.rows, self.last, self.queued, self.session, self.saved_session = {}, {}, {}, None, None
                    self.times, self.groups, self.readings, self.written, self.periods = {}, {}, {}, {}, {}
                    self.numbers = {}

    def kind(self, key, item):
        """What the plugin says about an item; None when it says nothing."""
        if key[1] != "monitors" or key[0] not in self.known_kinds:
            return None
        kinds, known = self.known_kinds[key[0]]
        if item not in known:
            known[item] = kind_of(item, kinds)
        return known[item]

    def read_again(self, device_id, advanced, current):
        """Numbers that were read again and are the same have a row of their own in the store.

        current: the values that come with this reading, if any; the changed ones are not for here.
        """
        numbers = self.numbers.get((device_id, "monitors"), {})
        last = self.last.get((device_id, "monitors"), {})
        for item, number in numbers.items():
            group = group_of(item, self.groups[device_id])
            if group in advanced and (not current or current.get(item) == last.get(item)):
                self.batch.series[device_id, item] = group, "series"
                self.batch.samples[device_id, item, self.readings[device_id, group].until] = number

    def read(self, device_id, read_at):
        """Extend the periods in which the groups of items were read.

        Returns the groups with a new period, and all that were read since the last time.
        """
        self.groups[device_id] = tuple(sorted(read_at or ()))
        started, advanced = set(), set()
        for group, at in (read_at or {}).items():
            reading = self.readings.get((device_id, group))
            step = at - reading.until if reading else 0
            if reading is None or reading.closed or abs(step) > longest_wait(reading.usual):
                if reading and not reading.closed and step < 0:  # the clock was set back
                    for part in ("monitors", "state"):
                        self.written[device_id, part, group] = at - 1
                usual = reading.usual if reading else None
                if step > 0 and not reading.closed and reading.until == reading.start:
                    # Twice in a row: this is the interval, not an outage.
                    usual = step
                self.readings[device_id, group] = reading = Reading(at, usual)
                started.add(group)
                advanced.add(group)
            elif step > 0:
                advanced.add(group)
                # One early reading, asked for by an operator, does not make the next one late.
                reading.usual = max(step, (reading.usual or 0) // 2)
                reading.until = at
            self.periods[device_id, group, reading.start] = reading.until, reading.usual
            if self.store:
                self.batch.periods[device_id, group, reading.start] = reading.until, reading.usual
        return started, advanced

    def repeat(self, device_id, started, seen, but=None):
        """Write unchanged values again in a new period: what they did in the gap before it is not known."""
        for part in ("monitors", "state"):
            if part != but:
                self.put((device_id, part), {
                    item: value for item, value in self.last.get((device_id, part), {}).items()
                    if group_of(item, self.groups[device_id]) in started}, seen)

    def put(self, key, values, seen):
        """Queue rows, each at the time its item was read."""
        device_id, part = key
        groups, times = self.groups.get(device_id, ()), {}
        for item, value in values.items():
            group = group_of(item, groups)
            if group not in times:
                times[group] = (seen, seen) if group is None else self.moment(device_id, part, group)
            read, at = times[group]
            self.rows[device_id, item, at] = value
            if self.store:
                self.hand_over(key, item, group, value, item in self.switches.get(key, ()), read, at)

    def hand_over(self, key, item, group, value, switch, read, at):
        """One changed value for the store."""
        numbers = self.numbers.setdefault(key, {})
        number = reading_of(value, self.kind(key, item), switch)
        if number is not None:
            numbers[item] = number
            self.batch.series[key[0], item] = group or "", "series"
            self.batch.samples[key[0], item, read] = number
        elif numbers.pop(item, None) is None or value is not None:  # a number that is gone just has no more rows
            self.batch.series[key[0], item] = group or "", "change"
            self.batch.changes[key[0], item, at] = value

    def moment(self, device_id, part, group):
        """When a group was read, and the time for the row, which is not before the session."""
        at = self.readings[device_id, group].until
        last = self.written.get((device_id, part, group))
        if last is not None and at <= last:
            # Changed without being read again, for example by an operator or because reading fails now:
            # the node noticed when it looked at the other values.
            other = self.readings.get((device_id, ""))
            at = max(last + 1, other.until if other else 0)
        self.written[device_id, part, group] = read = at
        if last is None:
            # Read before this session, for example while this node was restarting. The value holds from
            # the start of the session, and is looked up there.
            at = max(at, self.floor)
        self.session = min(self.session, max(at, self.floor))
        return read, at

    def leave(self, key, seen):
        """The device cannot be seen any more: its values are unknown right after they were last read."""
        device_id, part = key
        for group in self.groups.get(device_id, ()):
            reading = self.readings[device_id, group]
            reading.closed = True
            self.written[key + (group,)] = max(reading.until, self.written.get(key + (group,), 0)) + 1
        for item in self.last.pop(key, {}):
            group = group_of(item, self.groups.get(device_id, ()))
            at = seen if group is None else self.written[key + (group,)]
            self.rows[device_id, item, at] = None
            if self.store:
                self.hand_over(key, item, group, None, False, at, at)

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
            db.executemany("""INSERT INTO read_period VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (device_id, read_group, from_ms) DO UPDATE SET
                until_ms = max(until_ms, excluded.until_ms), interval_ms = excluded.interval_ms""",
                [(*period, *reached) for period, reached in self.periods.items()])
            if self.saved_session is not None and self.saved_session != self.session:
                db.execute("DELETE FROM value_session WHERE started_ms = ?", (self.saved_session,))
            db.execute("""INSERT INTO value_session (started_ms, until_ms) VALUES (?, ?)
                ON CONFLICT (started_ms) DO UPDATE SET until_ms = excluded.until_ms""", (self.session, until))
        self.rows, self.periods, self.until, self.saved_session = {}, {}, until, self.session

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
            unread = self.unread(db, device_id, end) if sessions else {}
            found = []
            for started, until in sessions:
                since, until = max(start, started), min(end, until)
                changes = []
                for series, item in names.items():
                    first = db.execute("""SELECT max(at_ms) FROM value_history
                        WHERE series = ? AND at_ms BETWEEN ? AND ?""", (series, started, since)).fetchone()[0]
                    first = since if first is None else first
                    changes += [(at, item, value) for at, value in db.execute(
                        "SELECT at_ms, value FROM value_history WHERE series = ? AND at_ms >= ? AND at_ms < ?",
                        (series, first, until))]
                    changes += [(at, item, None) for at, wait in unread.get(group_of(item, tuple(unread)), ())
                                if first <= at < until and at + wait < until]
                changes.sort(key=lambda change: change[0])
                changes = [(max(at, since), item, value) for at, item, value in changes]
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

    @staticmethod
    def unread(db, device_id, end):
        """{group of items: [(when it stopped being read, for how long that may just be waiting)]} in ms."""
        found = {}
        for group, until, interval, followed, covered in db.execute("""
                SELECT read_group, until_ms, interval_ms, EXISTS (SELECT 1 FROM read_period n
                    WHERE n.device_id = p.device_id AND n.read_group = p.read_group AND n.from_ms > p.from_ms),
                    EXISTS (SELECT 1 FROM read_period o
                    WHERE o.device_id = p.device_id AND o.read_group = p.read_group AND o.from_ms != p.from_ms
                        AND p.until_ms + 1 BETWEEN o.from_ms AND o.until_ms)
                FROM read_period p WHERE device_id = ? AND from_ms < ?""", (device_id, end)):
            stops = found.setdefault(group, [])
            if not covered:  # it is when the clock was set back
                stops.append((until + 1, 0 if followed else longest_wait(interval)))
        return found
