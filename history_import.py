"""Take the history in an SQLite file over into the one that is being written now.

The file may be of either form: with the tables value_series and value_history, which had one row per
change of anything, or with those of history_store.py. It is only read. When it is the very file
that is being written, its older tables are taken over and stay as they are.

This goes on beside the recording, a little after each flush, and history_import in the database says
how far it is, so it goes on after a restart as well. Doing a part twice does no harm.

The older form does not say when a number was read, only when it changed. So its numbers become rows
of "change", which say the same, rather than readings nobody made.

Numbers without a unit get the one their plugin says, see units.py.
"""
import json
import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic, time

from channel_names import from_assignments
from history_store import DAY, HOUR, KEEP_DAYS, LOOK_BACK, MINUTE, Batch, DatabaseError, group_of, is_postgres
from units import Past, beside

LOG = logging.getLogger(__name__)
ROWS = 20_000  # written together
PATIENCE = 2  # seconds after each flush
PAUSE = 60  # seconds after an error
KEEP_SAMPLES = (KEEP_DAYS - 2) * DAY  # of older ones only the minutes, so that none is lost halfway


def open_file(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=5)


def tables(db):
    return {name for name, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def check_file(path):
    """Raise ValueError unless there is a history in the file."""
    try:
        with closing(open_file(path)) as db:
            found = tables(db)
    except (sqlite3.Error, OSError, ValueError) as error:
        raise ValueError(f"取り込む履歴のファイルを開けません: {error}") from None
    if not found & {"value_series", "sample"}:
        raise ValueError("取り込む履歴に、METIS の監視履歴の SQLite ファイルを指定してください")


class Importer:
    def __init__(self, store, names, path=""):
        self.store, self.names = store, names
        own = "" if is_postgres(store.target) else store.target
        self.sources = [(own, "")] if own else []  # (file, its name in history_import)
        if path and not (own and Path(path).resolve() == Path(own).resolve()):
            self.sources.append((path, str(Path(path).resolve())))
        self.work = None  # the generator that goes through one file
        self.waits_until = 0
        self.finished = 0  # files; graphs look at the history again when it changes
        self.state = None

    def status(self):
        """{file, done, total, error} of the last file, or None when there is nothing to take over."""
        return self.state

    def go_on(self):
        """Do a part of what is left."""
        deadline = monotonic() + PATIENCE
        while self.sources and self.waits_until <= monotonic() < deadline:
            path, name = self.sources[0]
            try:
                if self.work is None:
                    self.work = self.through(path, name)
                if next(self.work, None) is None:
                    self.sources.pop(0)
                    self.work = None
                    self.finished += 1
            except Exception as error:  # the recording goes on, and this is tried again
                LOG.warning("Could not take over the history in %s: %s", path, error,
                            exc_info=not isinstance(error, (sqlite3.Error, OSError, DatabaseError)))
                self.state = {"done": 0, "total": 0, **(self.state or {}), "file": path, "error": str(error)}
                self.work, self.waits_until = None, monotonic() + PAUSE

    def write(self, batch, name, position, finished=False):
        with self.store.lock:
            self.store.database.open()
            self.store.database.write(batch, sum_up=False)
        with self.store.session(write=True) as run:
            run("""INSERT INTO history_import VALUES (?, ?, ?) ON CONFLICT (source) DO UPDATE
                SET position = excluded.position, finished = excluded.finished""",
                (name, json.dumps(position), int(finished)))

    def through(self, path, name):
        """Take one file over; yields after each part."""
        with self.store.session() as run:
            row = run("SELECT position, finished FROM history_import WHERE source = ?", (name,))
        if row and row[0][1]:
            return
        position = json.loads(row[0][0]) if row else [0, 0, -1]
        with closing(open_file(path)) as db:
            there = tables(db)
            older = "value_series" in there and not (name and "history_import" in there and db.execute(
                "SELECT 1 FROM history_import WHERE source = '' AND finished = 1").fetchone())
            newer = bool(name) and "sample" in there
            if not older and not newer and "channel_assignment" not in there:
                return
            LOG.info("Taking over the history in %s", path)
            self.take_names(db, there)
            if position == [0, 0, -1]:
                self.write(self.periods(db, there, older, copy=bool(name)), name, position)
            yield True
            # [(kind of work, series in the file, device, item, group or None, kind, unit)]
            work = [("value_history", *row, None, "change", "") for row in db.execute(
                "SELECT series, device_id, item FROM value_series ORDER BY series")] if older else []
            if newer:
                unit = "unit" if any(row[1] == "unit" for row in db.execute("PRAGMA table_info(series)")) else "''"
                series = db.execute(f"""SELECT series, device_id, item, read_group, kind, {unit}
                    FROM series ORDER BY series""").fetchall()
                work += [(table, *row) for table in ("change", "sample", "sample_1m") for row in series]
            groups = {}
            if "read_period" in there:
                for device, group in db.execute("SELECT DISTINCT device_id, read_group FROM read_period"):
                    groups.setdefault(device, set()).add(group)
            groups = {device: tuple(found | {""}) for device, found in groups.items()}
            start = int(time() * 1000) // MINUTE * MINUTE - KEEP_SAMPLES
            total = len(work)
            batch, rows = Batch(), 0
            for index, (table, series, device, item, group, kind, unit) in enumerate(work):
                self.state = {"file": path, "done": index, "total": total, "error": ""}
                if index < position[0]:
                    continue
                last = position[1] if index == position[0] else -2**62
                if group is None:
                    group = group_of(item, groups.get(device, ("",)))
                first = self.first(device, item) if table == "value_history" else None
                past = None if unit else Past(item, self.said(db, device, beside(item), older, newer))
                places = {}  # unit -> place
                while True:
                    found = self.rows(db, table, series, last, first, start)
                    for at, *values in found:
                        if table == "change":
                            values = [values[0] if values[1] is None else values[1]]
                        reads, now_unit = values[3:], unit
                        if past:
                            # A minute has the time it began, which may be before its first reading.
                            converted = [past(at + (MINUTE - 1 if reads else 0), value) for value in values[:3]]
                            values = [value for value, _ in converted]
                            # Where it is gone it has no unit of its own.
                            now_unit = converted[0][1] if values[0] is not None else batch.series.get(
                                (device, item), (None, None, ""))[2]
                        if now_unit not in places:
                            places[now_unit] = self.known(device, item, group, kind, now_unit)
                        if batch.series.setdefault((device, item), places[now_unit])[2] != now_unit:
                            self.write(batch, name, [index, last, 0])
                            batch, rows = Batch(), 0
                            batch.series[device, item] = places[now_unit]
                        key, last, rows = (device, item, at), at, rows + 1
                        if table in ("value_history", "change"):
                            batch.changes[key] = values[0]
                        elif table == "sample":
                            batch.samples[key] = values[0]
                        else:
                            batch.minutes[key] = (*values[:3], *reads)
                    if rows >= ROWS:
                        self.write(batch, name, [index, last, 0])
                        batch, rows = Batch(), 0
                        yield True
                    if len(found) < ROWS:
                        break
            if rows:
                self.write(batch, name, [total, 0, 0])
                yield True
            if newer and is_postgres(self.store.target):
                now = int(time() * 1000)
                for at in range(start, now - LOOK_BACK + HOUR, HOUR):
                    with self.store.lock:
                        self.store.database.open()
                        self.store.database.sum_up(at, at + HOUR)
                    yield True
            self.write(Batch(), name, [total, 0, 0], finished=True)
            self.state = {"file": path, "done": total, "total": total, "error": ""}
            LOG.info("Took over the history in %s", path)

    def known(self, device, item, group, kind, unit):
        """(group, kind, unit) as they are in the database already."""
        with self.store.session() as run:
            found = run("SELECT read_group, kind FROM series WHERE device_id = ? AND item = ? AND unit = ?",
                        (device, item, unit))
        return (*(found[0] if found else (group, kind)), unit)

    def first(self, device, item):
        """The time of its first reading in the database, or None."""
        with self.store.session() as run:
            return run("SELECT min(at_ms) FROM sample JOIN series USING (series) WHERE device_id = ? AND item = ?",
                       (device, item))[0][0]

    @staticmethod
    def said(db, device, item, older, newer):
        """[(at, unit)] as the item with the unit said it."""
        found = []
        if item and older:
            found += db.execute("""SELECT at_ms, value FROM value_history JOIN value_series USING (series)
                WHERE device_id = ? AND item = ?""", (device, item)).fetchall()
        if item and newer:
            found += db.execute("""SELECT at_ms, text FROM change JOIN series USING (series)
                WHERE device_id = ? AND item = ?""", (device, item)).fetchall()
        return sorted(found, key=lambda row: row[0])

    def rows(self, db, table, series, last, first, start):
        """The next rows of a series after last.

        first: from then on its numbers were already written to both. start: samples before that will be
        removed soon, and only their minutes are needed.
        """
        if table == "value_history":
            return db.execute("""SELECT at_ms, value FROM value_history WHERE series = ? AND at_ms > ? AND at_ms < ?
                ORDER BY at_ms LIMIT ?""", (series, last, 2**62 if first is None else first, ROWS)).fetchall()
        if table == "change":
            return db.execute("""SELECT at_ms, number, text FROM change WHERE series = ? AND at_ms > ?
                ORDER BY at_ms LIMIT ?""", (series, last, ROWS)).fetchall()
        if table == "sample":
            return db.execute("""SELECT at_ms, value FROM sample WHERE series = ? AND at_ms > ?
                ORDER BY at_ms LIMIT ?""", (series, max(last, start - 1), ROWS)).fetchall()
        # The database sums up the samples by itself, from start on.
        return db.execute("""SELECT at_ms, mean, low, high, reads FROM sample_1m WHERE series = ? AND at_ms > ? AND at_ms < ?
            ORDER BY at_ms LIMIT ?""", (series, last, start, ROWS)).fetchall()

    @staticmethod
    def periods(db, there, older, copy):
        """When the values were read. Before that was recorded: when the node was recording."""
        batch, first = Batch(), {}
        if "read_period" in there:
            for device, group, since, until, interval in db.execute(
                    "SELECT device_id, read_group, from_ms, until_ms, interval_ms FROM read_period"):
                if copy:
                    batch.periods[device, group, since] = until, interval
                if group == "":
                    first[device] = min(since, first.get(device, since))
        if older:
            sessions = db.execute("SELECT started_ms, until_ms FROM value_session").fetchall()
            for device, in db.execute("SELECT DISTINCT device_id FROM value_series").fetchall():
                for since, until in sessions:
                    until = min(until, first.get(device, until + 1) - 1)
                    if since <= until:
                        batch.periods.setdefault((device, "", since), (until, None))
        return batch

    def take_names(self, db, there):
        """Experiments and channels, unless there are some already."""
        experiments, channels = [], []
        if "channel_map" in there:
            experiments = db.execute("SELECT * FROM experiment").fetchall()
            channels = db.execute("SELECT * FROM channel_map").fetchall()
        if not experiments and not channels and "channel_assignment" in there:
            experiments, channels = from_assignments(db.execute("""SELECT experiment_id, logical_channel,
                device_id, item, from_ms, until_ms FROM channel_assignment""").fetchall())
        with self.store.session(write=True) as run:
            if (experiments or channels) and not run("SELECT 1 FROM experiment UNION ALL SELECT 1 FROM channel_map LIMIT 1"):
                run.many("INSERT INTO experiment VALUES (?, ?, ?)", experiments)
                run.many("INSERT INTO channel_map VALUES (?, ?, ?, ?, ?)", channels)
                self.names.loaded = False
