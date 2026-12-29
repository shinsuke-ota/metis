"""Names for recorded items, and the periods of experiments, in the monitor history file.

channel_map says which item a channel's name ("beam") stands for, and since when: it follows the
cabling. experiment says when each experiment ran. The two are kept apart because experiments change
often and the cabling rarely; the views bring them together (channel_log, experiment_log).
"""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from time import time

KEEP = object()  # leave this end of a period as it is
TABLES = """
CREATE TABLE experiment (
    experiment_id TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER, PRIMARY KEY (experiment_id, from_ms)
);
CREATE TABLE channel_map (
    logical_channel TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER, device_id TEXT NOT NULL,
    item TEXT NOT NULL, PRIMARY KEY (logical_channel, from_ms)
);
"""
# part is the rest of the item's name when the channel stands for a group of items ("" otherwise).
# The value a channel already had when a period began is shown at that moment.
LOG = """
    SELECT {columns}, substr(s.item, length(a.item) + 2) AS part, max(h.at_ms, a.from_ms) AS at_ms,
        strftime('%Y-%m-%dT%H:%M:%fZ', max(h.at_ms, a.from_ms) / 1000.0, 'unixepoch') AS at,
        h.value, s.device_id, s.item
    FROM {periods} a
    JOIN value_series s ON s.device_id = a.device_id
        AND (s.item = a.item OR (s.item > a.item || '/' AND s.item < a.item || '0'))
    JOIN value_history h ON h.series = s.series AND (a.until_ms IS NULL OR h.at_ms < a.until_ms)
        AND h.at_ms >= coalesce((SELECT max(at_ms) FROM value_history WHERE series = s.series AND at_ms BETWEEN
            (SELECT max(started_ms) FROM value_session WHERE a.from_ms BETWEEN started_ms AND until_ms)
            AND a.from_ms), a.from_ms)"""
BOTH = """(SELECT e.experiment_id, m.logical_channel, m.device_id, m.item, max(m.from_ms, e.from_ms) AS from_ms,
        CASE WHEN m.until_ms IS NULL THEN e.until_ms WHEN e.until_ms IS NULL THEN m.until_ms
             ELSE min(m.until_ms, e.until_ms) END AS until_ms
    FROM experiment e JOIN channel_map m ON (e.until_ms IS NULL OR m.from_ms < e.until_ms)
        AND (m.until_ms IS NULL OR e.from_ms < m.until_ms))"""
VIEWS = f"""
DROP VIEW IF EXISTS channel_log;
DROP VIEW IF EXISTS experiment_log;
CREATE VIEW channel_log AS {LOG.format(columns="a.logical_channel", periods="channel_map")};
CREATE VIEW experiment_log AS {LOG.format(columns="a.experiment_id, a.logical_channel", periods=BOTH)};
"""


def iso(at_ms):
    return None if at_ms is None else datetime.fromtimestamp(at_ms / 1000, timezone.utc).isoformat()


def ms(moment):
    return round(moment.timestamp() * 1000)


def from_assignments(rows):
    """Split (experiment, channel, device, item, from, until), as kept before, into the two tables."""
    experiments, channels = {}, {}
    for experiment, logical, device, item, start, end in rows:
        known = experiments.setdefault(experiment, [start, end])
        known[0] = min(known[0], start)
        known[1] = None if end is None or known[1] is None else max(known[1], end)
        channels.setdefault(logical, []).append([experiment, start, end, device, item])
    found = []
    for logical, periods in channels.items():
        merged = []
        for period in sorted(periods, key=lambda period: period[1]):
            last = merged[-1] if merged else None
            if last and last[3:] == period[3:] and (last[2] is None or period[1] <= last[2]):
                last[2] = None if last[2] is None or period[2] is None else max(last[2], period[2])
            else:
                merged.append(list(period))
        clash = any(one[2] is None or one[2] > other[1] for one, other in zip(merged, merged[1:]))
        found += [(f"{logical} ({period[0]})", *period[1:]) for period in periods] if clash else \
            [(logical, *period[1:]) for period in merged]
    return [(name, *period) for name, period in experiments.items()], found


class ChannelNames:
    def __init__(self, path):
        """The history's own tables must exist already."""
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if "channel_map" not in tables:
                for statement in TABLES.split(";")[:-1]:
                    db.execute(statement)
                if "channel_assignment" in tables:  # stays in the file, unused
                    experiments, channels = from_assignments(db.execute("""SELECT experiment_id, logical_channel,
                        device_id, item, from_ms, until_ms FROM channel_assignment""").fetchall())
                    db.executemany("INSERT INTO experiment VALUES (?, ?, ?)", experiments)
                    db.executemany("INSERT INTO channel_map VALUES (?, ?, ?, ?, ?)", channels)
            for statement in VIEWS.split(";")[:-1]:
                db.execute(statement)
        self.channels = self.read_channels()

    def read_channels(self):
        """{channel: [(from, until or None, device, item)]}, times in seconds."""
        channels = {}
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            for name, start, end, device, item in self.rows(db, "channel_map"):
                channels.setdefault(name, []).append((start / 1000, None if end is None else end / 1000, device, item))
        return channels

    @staticmethod
    def rows(db, table):
        """[name, from, until, ...] of every period, in order of time."""
        return [list(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY from_ms")]

    @staticmethod
    def write(db, table, rows):
        rows.sort(key=lambda row: row[1])
        last = {}
        for row in rows:
            name, start, end = row[:3]
            if end is not None and end <= start:
                raise ValueError(f"{name} の終了が、開始より後になっていません")
            if name in last and (last[name] is None or last[name] > start):
                raise ValueError(f"{name} の期間が、前後の期間と重なります")
            last[name] = end
        db.execute(f"DELETE FROM {table}")
        if rows:
            db.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(rows[0]))})", rows)

    def listing(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            return {"devices": [row[0] for row in db.execute("SELECT DISTINCT device_id FROM value_series ORDER BY 1")],
                    "experiments": [{"experiment_id": name, "valid_from": iso(start), "valid_until": iso(end)}
                                    for name, start, end in self.rows(db, "experiment")],
                    "channels": [{"logical_channel": name, "device_id": device, "item": item,
                                  "valid_from": iso(start), "valid_until": iso(end)}
                                 for name, start, end, device, item in sorted(self.rows(db, "channel_map"))]}

    def items(self, device_id):
        """What a channel can stand for: single items, and the groups they are in."""
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            items = {row[0] for row in db.execute("SELECT item FROM value_series WHERE device_id = ?", (device_id,))}
        groups = {item[:at] for item in items for at, letter in enumerate(item) if letter == "/"}
        return {"groups": sorted(groups - items), "items": sorted(items)}

    def assign(self, logical, device_id, item, starts_at=None):
        """The channel stands for item from now, or starts_at, on; its previous assignment ends then."""
        start = ms(starts_at) if starts_at else int(time() * 1000)
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM value_series WHERE device_id = ? AND (item = ? OR (item > ? AND item < ?))",
                              (device_id, item, item + "/", item + "0")).fetchone():
                raise ValueError("監視履歴に保存されている機器と項目を指定してください")
            rows = self.rows(db, "channel_map")
            for row in rows:
                if row[0] == logical and row[2] is None:
                    if row[3:] == [device_id, item]:
                        raise ValueError(f"{logical} は、すでにこの項目を指しています。日時は表で変更できます")
                    row[2] = start
            self.write(db, "channel_map", [*rows, [logical, start, None, device_id, item]])
        self.channels = self.read_channels()

    def add_experiment(self, name, starts_at=None, ends_at=None, alone=True):
        """alone: the experiments before and after it do not overlap with it."""
        start, end = ms(starts_at) if starts_at else int(time() * 1000), ms(ends_at) if ends_at else None
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            rows = self.rows(db, "experiment")
            if any(row[0] == name and row[1] <= start and row[2] is None for row in rows):
                raise ValueError(f"実験 {name} は、すでに続いています。日時は表で変更できます")
            if alone:
                for row in rows:
                    if row[1] < start and row[2] is None:
                        row[2] = start
                end = min((row[1] for row in rows if row[1] > start), default=None) if end is None else end
            self.write(db, "experiment", [*rows, [name, start, end]])

    def change_periods(self, table, changes, remove=False):
        """changes: [(name, start as it is, new start or KEEP, new end, None or KEEP)], all or none.

        remove: take these periods away instead, with KEEP for both ends.

        What ended where a period began goes on ending there: an earlier assignment of the same
        channel, or whatever experiment came before. When a period that has not ended is removed, what
        it had put an end to goes on, as if it had never been registered. Removing one that has ended
        leaves its time without a name. The recorded values stay in either case.
        """
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            before = self.rows(db, table)
            rows = [list(row) for row in before]
            for name, old_start, start, end in changes:
                index = next((i for i, row in enumerate(before) if row[:2] == [name, ms(old_start)]), None)
                if index is None:
                    raise ValueError("指定した期間が見つかりません。「更新」を押してください")
                if start is not KEEP:
                    rows[index][1] = ms(start)
                    for old, row in zip(before, rows):
                        if old[2] == before[index][1] and (table == "experiment" or old[0] == name):
                            row[2] = ms(start)
            removed = [(name, ms(start)) for name, start, *_ in changes] if remove else []
            for gone in [row for row in reversed(rows) if (row[0], row[1]) in removed]:  # the latest first
                rows.remove(gone)
                for row in rows:
                    if gone[2] is None and row[2] == gone[1] and (table == "experiment" or row[0] == gone[0]):
                        row[2] = None
            for name, old_start, _, end in changes:
                if end is not KEEP:
                    index = next(i for i, row in enumerate(before) if row[:2] == [name, ms(old_start)])
                    rows[index][2] = end and ms(end)
            self.write(db, table, rows)
        self.channels = self.read_channels()
