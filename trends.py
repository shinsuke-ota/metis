"""The recent past of chosen readings, for the graphs of the summary page.

Every second is kept in memory for an hour. Ten-second means with their lowest and highest value go
to an SQLite file of their own for a week, so graphs survive a restart. This is a display buffer of
the node that serves the page; the measurement record is monitor_history.py.
"""
import logging
import math
import sqlite3
from collections import deque
from contextlib import closing
from pathlib import Path
from threading import Lock
from time import time

LOG = logging.getLogger(__name__)
SECONDS = 3600
BUCKET = 10
KEEP = 8 * 86400
POINTS = 360  # drawn across the width of a graph
SCHEMA = """
CREATE TABLE IF NOT EXISTS trend_series (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS trend (
    series INTEGER NOT NULL, at INTEGER NOT NULL, mean REAL NOT NULL, low REAL NOT NULL, high REAL NOT NULL,
    PRIMARY KEY (series, at)
) WITHOUT ROWID;
"""


class Trends:
    def __init__(self, path):
        self.path = Path(path)
        self.recent = {}  # series -> deque of (time, value)
        self.buckets = {}  # series -> [start, sum, count, low, high] being filled
        self.full = []  # finished buckets waiting to be written
        self.pruned = 0.0
        self.lock = Lock()  # one writer at a time
        self.ready = False

    def database(self):
        db = sqlite3.connect(self.path, timeout=5)
        if not self.ready:
            db.executescript(SCHEMA)
            self.ready = True
        return db

    def record(self, values, now=None):
        """Called about once a second with {series: number} for the series that have a value now."""
        now = time() if now is None else now
        for name, value in values.items():
            self.recent.setdefault(name, deque(maxlen=SECONDS)).append((now, value))
            start = int(now // BUCKET) * BUCKET
            bucket = self.buckets.get(name)
            if bucket is None or bucket[0] != start:
                if bucket:
                    self.full.append((name, *bucket))
                self.buckets[name] = [start, value, 1, value, value]
            else:
                bucket[1] += value
                bucket[2] += 1
                bucket[3], bucket[4] = min(bucket[3], value), max(bucket[4], value)
        for name, bucket in list(self.buckets.items()):  # series that stopped
            if bucket[0] + 2 * BUCKET <= now:
                self.full.append((name, *self.buckets.pop(name)))
        for name, points in list(self.recent.items()):
            while points and points[0][0] < now - SECONDS:
                points.popleft()
            if not points:
                del self.recent[name]

    def finish(self, now=None):
        """Move unfinished buckets out as well, before the node stops."""
        self.full += [(name, *bucket) for name, bucket in self.buckets.items()]
        self.buckets = {}
        self.flush(now)

    def flush(self, now=None):
        """Write finished buckets. Blocking: run it in a thread."""
        with self.lock:
            rows, self.full = self.full, []
            now = time() if now is None else now
            if not rows:
                return
            try:
                with closing(self.database()) as db, db:
                    db.executemany("INSERT OR IGNORE INTO trend_series (name) VALUES (?)", {(row[0],) for row in rows})
                    db.executemany("""INSERT OR REPLACE INTO trend (series, at, mean, low, high)
                        SELECT id, ?, ?, ?, ? FROM trend_series WHERE name = ?""",
                        [(start, total / count, low, high, name) for name, start, total, count, low, high in rows])
                    if now - self.pruned > 3600:
                        self.pruned = now
                        db.execute("DELETE FROM trend WHERE at < ?", (now - KEEP,))
            except sqlite3.Error:
                LOG.exception("Could not save trends to %s", self.path)

    def stored(self, name, start, end):
        try:
            with closing(self.database()) as db:
                return [(at + BUCKET / 2, mean, low, high, BUCKET) for at, mean, low, high in db.execute(
                    """SELECT at, mean, low, high FROM trend JOIN trend_series ON id = series
                    WHERE name = ? AND at >= ? AND at < ? ORDER BY at""", (name, start, end))]
        except sqlite3.Error:
            LOG.exception("Could not read trends from %s", self.path)
            return []

    def points(self, name, recent, span, now):
        """[time, mean, low, high] across the span, with None where values are missing."""
        start = now - span
        recent = [(at, value, value, value, 1) for at, value in recent if at >= start]
        # Seconds are only needed for short spans; elsewhere they fill in what is not written yet.
        if span > SECONDS:
            recent = [point for point in recent if point[0] >= now - 3 * BUCKET]
        first = recent[0][0] if recent else now
        found = self.stored(name, start, first - BUCKET) + recent
        step, result, group, last = span / POINTS, [], [], None

        def close():
            if group:
                result.append([sum(p[0] for p in group) / len(group), sum(p[1] for p in group) / len(group),
                               min(p[2] for p in group), max(p[3] for p in group)])
                group.clear()

        for point in found:
            if last and point[0] - last[0] > 3 * max(point[4], last[4]):
                close()
                result.append(None)
            elif group and math.floor(point[0] / step) != math.floor(group[0][0] / step):
                close()
            group.append(point)
            last = point
        close()
        return result

    def snapshot(self, names):
        """What points() needs from memory; taken on the event loop before the blocking part."""
        return {name: list(self.recent.get(name, ())) for name in names}
