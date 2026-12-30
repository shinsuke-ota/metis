"""The recent past of chosen readings, for the graphs of the summary page.

Every second is kept in memory for an hour. Ten-second means with their lowest and highest value go
to an SQLite file of their own for a week, so graphs survive a restart. This is a display buffer of
the node that serves the page; the measurement record is the monitor history. Graphs of a chosen time
are drawn from that record itself (window()), so that short gaps can be seen.
"""
import logging
import math
import sqlite3
from collections import deque
from contextlib import closing
from pathlib import Path
from threading import Lock
from time import monotonic, time

from devices.readings import finite, stored
from history_store import KEEP_DAYS, MINUTE, DatabaseError

LOG = logging.getLogger(__name__)
SECONDS = 3600
BUCKET = 10
KEEP = 8 * 86400
CHUNK = 6 * 3600  # read from the history at once
PATIENCE = 2  # seconds a request may spend on that; the next one goes on
POINTS = 360  # drawn across the width of a graph
WINDOW_POINTS = 720  # the same for a chosen time
EXACT = 2 * 3600  # seconds of a chosen time up to which every reading is looked at, not the minutes
LONGEST = 366 * 86400
SCHEMA = """
CREATE TABLE IF NOT EXISTS trend_series (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS trend (
    series INTEGER NOT NULL, at INTEGER NOT NULL, mean REAL NOT NULL, low REAL NOT NULL, high REAL NOT NULL,
    PRIMARY KEY (series, at)
) WITHOUT ROWID;
"""


def numbers(past, places):
    """(start, end, number) of a reading, from what the history had at its places."""
    for start, end, items in past:
        value = None
        for place in places:
            if place.online and not items.get(place.online):
                continue
            below = {item[len(place.item):]: found for item, found in items.items()
                     if item == place.item or item.startswith(place.item + "/")}
            if below:
                # "" is the item itself; what is below it is named without the first slash.
                value = place.number({name.removeprefix("/"): found for name, found in below.items()})
                break
        if finite(value):
            yield start, end, value


def means(past, places):
    """Ten-second (start, mean, low, high) of a reading, each value weighted by how long it lasted."""
    result, bucket, seconds, total, low, high = [], None, 0.0, 0.0, 0.0, 0.0
    for start, end, value in numbers(past, places):
        while start < end:
            at = int(start // BUCKET) * BUCKET
            if at != bucket:
                if seconds:
                    result.append((bucket, total / seconds, low, high))
                bucket, seconds, total, low, high = at, 0.0, 0.0, value, value
            part = min(end, at + BUCKET) - start
            seconds += part
            total += value * part
            low, high = min(low, value), max(high, value)
            start = min(end, at + BUCKET)
    if seconds:
        result.append((bucket, total / seconds, low, high))
    return result


def stretches(found, step):
    """[[(start, end, mean, low, high)]] per step of (start, end, number), a list for each time without a gap."""
    result, last = [], None  # last: when the number before this one ended
    for start, end, value in found:
        if last is None or start > last:
            result.append([])
        last = end
        while start < end:
            until = min(end, (start // step + 1) * step)
            if until <= start:  # rounding, right before a step
                until = end
            steps = result[-1]
            if steps and steps[-1][0] // step == start // step:
                since, before, total, low, high = steps[-1]
                steps[-1] = since, until, total + value * (until - start), min(low, value), max(high, value)
            else:
                steps.append((start, until, value * (until - start), value, value))
            start = until
    return [[(start, end, total / (end - start), low, high) for start, end, total, low, high in steps] for steps in result]


class Trends:
    def __init__(self, path):
        self.path = Path(path)
        self.recent = {}  # series -> deque of (time, value)
        self.buckets = {}  # series -> [start, sum, count, low, high] being filled
        self.full = []  # finished buckets waiting to be written
        self.pruned = 0.0
        self.lock = Lock()  # one writer at a time
        self.history = None  # the ValueHistory that was read, with the files it has taken over, and what of it: series -> [from, until]
        self.filled = {}
        self.filling = Lock()
        self.looking = Lock()  # one chosen time at a time: reading it takes the processor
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
                self.write([(name, start, total / count, low, high) for name, start, total, count, low, high in rows],
                           now, "REPLACE")
            except sqlite3.Error:
                LOG.exception("Could not save trends to %s", self.path)

    def write(self, rows, now, conflict):
        with closing(self.database()) as db, db:
            db.executemany("INSERT OR IGNORE INTO trend_series (name) VALUES (?)", {(row[0],) for row in rows})
            db.executemany(f"""INSERT OR {conflict} INTO trend (series, at, mean, low, high)
                SELECT id, ?, ?, ?, ? FROM trend_series WHERE name = ?""", [(*row[1:], row[0]) for row in rows])
            if now - self.pruned > 3600:
                self.pruned = now
                db.execute("DELETE FROM trend WHERE at < ?", (now - KEEP,))

    def fill(self, history, names, start, now):
        """Add what the history has since start and the buffer lacks. Blocking: run it in a thread.

        Newest first, and only as much as fits in a moment. Returns whether that was all.
        """
        deadline = monotonic() + PATIENCE
        if not self.filling.acquire(timeout=PATIENCE):
            return False
        try:
            source = history, history.importer.finished  # which adds to the past
            if source != self.history:
                self.history, self.filled = source, {}
            start, end = int(start // BUCKET) * BUCKET, int((history.until or 0) / 1000 // BUCKET) * BUCKET
            waiting = list(dict.fromkeys(names))
            while waiting:
                for name in list(waiting):
                    done = self.filled.get(name)
                    if done is None or done[1] < end - CHUNK:
                        done = [end, end]
                    if done[1] < end:
                        since, until = done[1], end
                    elif start < done[0]:
                        since, until = max(start, done[0] - CHUNK), done[0]
                    else:
                        waiting.remove(name)
                        continue
                    self.copy(history, name, since, until, now)
                    self.filled[name] = [min(done[0], since), max(done[1], until)]
                    if monotonic() > deadline:
                        return False
            return True
        except (sqlite3.Error, DatabaseError):
            LOG.exception("Could not read the monitor history for graphs")
            return True
        finally:
            self.filling.release()

    def copy(self, history, name, start, end, now):
        device_id, _, key = name.partition("/")
        places = stored(key)
        items = {item for place in places for item in (place.item, place.online) if item}
        rows = [(name, *row) for row in means(history.past(device_id, items, start, end), places)]
        if rows:
            with self.lock:
                self.write(rows, now, "IGNORE")  # what was seen every second is finer than periodic records

    def stored(self, name, start, end):
        try:
            with closing(self.database()) as db:
                return [(at + BUCKET / 2, mean, low, high, BUCKET) for at, mean, low, high in db.execute(
                    """SELECT at, mean, low, high FROM trend JOIN trend_series ON id = series
                    WHERE name = ? AND at >= ? AND at <= ? ORDER BY at""", (name, start, end))]
        except sqlite3.Error:
            LOG.exception("Could not read trends from %s", self.path)
            return []

    def window(self, history, sources, start, end, now):
        """points() for a chosen time, from the monitor history. Blocking: run it in a thread.

        Lines begin and end where the readings did, not at the next step.
        """
        step = (end - start) / WINDOW_POINTS
        exact = end - start <= EXACT and start > now - KEEP_DAYS * 86400
        minutes = 0 if exact else max(1, math.ceil(step / 60)) * MINUTE

        def look(column):
            for since, until, name in sources:
                device_id, _, key = name.partition("/")
                places = stored(key)
                items = {item for place in places for item in (place.item, place.online) if item}
                first, last = max(start, since or 0), end if until is None else min(end, until)
                if first < last:
                    yield from numbers(history.past(device_id, items, first, last, exact, minutes, column), places)
        with self.looking:
            found = [stretches(look(column), minutes / 1000 or step) for column in
                     (("mean",) if exact else ("mean", "low", "high"))]
        result = []
        for lines in zip(*found):
            if result:
                result.append(None)
            points = [[(mean[0] + mean[1]) / 2, mean[2], min(low[2:]), max(high[2:])]
                      for mean, low, high in zip(lines[0], lines[0 if exact else 1], lines[0 if exact else 2])]
            result += [[lines[0][0][0], *points[0][1:]], *points, [lines[0][-1][1], *points[-1][1:]]]
        return result

    def points(self, sources, recent, span, now, end=None):
        """[time, mean, low, high] across the span, with None where values are missing.

        sources: [(from, until, name)] in order, with None for no limit; recent: what snapshot() gave;
        end: of the span, unless it is now.
        """
        found, end = [], now if end is None else end
        for since, until, name in sources:
            first, last = max(end - span, since or 0), end if until is None else min(end, until)
            if first < last:
                found += self.found(name, recent[name], span, first, last, now)
        return self.thinned(found, span)

    def found(self, name, recent, span, start, end, now):
        recent = [(at, value, value, value, 1) for at, value in recent if start <= at < end]
        # Seconds are only needed for short spans; elsewhere they fill in what is not written yet.
        if span > SECONDS:
            recent = [point for point in recent if point[0] >= now - 3 * BUCKET]
        result, last = [], start
        for point in recent:
            if not result or point[0] - last > 3 * BUCKET:  # not in memory, but perhaps in the file
                result += self.stored(name, last, point[0] - BUCKET)
            result.append(point)
            last = point[0]
        if not result or end - last > 3 * BUCKET:
            result += self.stored(name, last, end - BUCKET)
        return result

    @staticmethod
    def thinned(found, span):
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
