"""Every monitor value of every device this node can see, for the monitor history.

Nothing is chosen by plugin or by item: whatever a device puts in monitors() is taken apart into
items ("amaneq/channels/35/rate"). A plugin can say what kind an item is (BaseDevice.history_kinds):
"series" has a row for every reading, "change" one whenever the value changes, and "off" none.
Without that, numbers are series and the rest is written when it changes. An item that disappeared,
for example because its device was disconnected, has a row with nothing in it. history_store.py has
the tables and writes them.

Times are those of the reading, given by the node that has the device, and are not changed on the way.
read_period says when each group of items that are read together was being read. Older nodes send no
times: what comes from those is written when it changes, with the time it arrived.

Names for the items, which stay the same when a module is replaced, are in channel_names.py.

observe() is called on the event loop and only queues; flush() does the work in a thread.
"""
import json
import logging
import math
from bisect import bisect_right
from statistics import median_low
from threading import Lock
from time import time

from channel_names import ChannelNames
from history_import import Importer
from history_store import MINUTE, Batch, group_of
from operation_log import redact
from units import Past, beside, convert_all

LOG = logging.getLogger(__name__)
MISSED = 3_000  # ms without a reading that past(exact=True) leaves out, or three times the usual interval
AROUND = 10  # readings before and after a time that are looked at for that
SHORTEST_GAP = 10_000  # ms without a reading before a period ends, or three times the usual interval
UNKNOWN_GAP = 180_000  # the same while the usual interval is not known yet; AMANEQ may be read once a minute
SAME = object()  # observed again without a change
IDENTITIES = (("id",), ("device_id",), ("channel",), ("instance",), ("service",), ("name",), ("line", "address"))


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
    def __init__(self, store, older=""):
        """store: a HistoryStore; older: an SQLite file whose history is to be taken over into it."""
        self.store = store
        self.names = ChannelNames(store)
        self.importer = Importer(store, self.names, older)
        self.batch = Batch()
        self.kinds = {}  # (device, part) -> {path: kind} as its plugin gave them
        self.known_kinds = {}  # device -> ({path: kind}, {item: kind} looked up already)
        self.switches = {}  # (device, part) -> items that are true or false
        self.units = {}  # (device, part) -> {item: unit} of those that have one
        self.numbers = {}  # (device, part) -> {item: number} written at every reading
        self.queued = {}  # (device, part) -> what was last handed over
        self.waiting = []  # observations not yet taken apart
        self.last = {}  # (device, part) -> {item: value} as last written
        self.times = {}  # (device, part) -> read_at last handed over
        self.untimed = set()  # devices whose node does not say when it read them
        self.groups = {}  # device -> its groups of items
        self.readings = {}  # (device, group) -> Reading
        self.written = {}  # (device, part, group) -> time of the last row
        self.lock = Lock()

    @property
    def until(self):
        """How far the database goes, in ms, or None."""
        return self.store.until

    def observe(self, device_id, values, part="monitors", now=None, read_at=None, kinds=None):
        """values: a dict, or None when the device can no longer be seen.

        read_at: {group of items: when it was read, in ms}, as the device's node gave it, or None.
        kinds: {path: kind of its items}, see kind_of().
        """
        key = device_id, part
        kinds = kinds or {}
        seen = int((time() if now is None else now) * 1000)
        timed = bool(read_at)
        read_at = read_at or {"": seen}
        if values is None:
            if self.queued.pop(key, None) is None:
                return
        elif key in self.queued and self.queued[key] == values and self.kinds.get(key, {}) == kinds:
            if part != "monitors" or self.times.get(key) == read_at:
                return
            values = SAME
        else:
            values = self.queued[key] = snapshot(values)
        self.times[key], self.kinds[key] = read_at, kinds
        self.waiting.append((key, values, seen, read_at, timed, kinds))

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

    def flush(self, now=None, closing=False):
        """Write what has been seen. Blocking, possibly for seconds: run it in a thread."""
        with self.lock:
            now_ms = int((time() if now is None else now) * 1000)
            waiting, self.waiting = self.waiting, []
            for observation in waiting:
                self.take(*observation)
            self.batch.until = now_ms
            self.store.add(self.batch)
            self.batch = Batch()
            self.store.flush()
            if not self.store.error and not self.store.left:
                self.store.until = now_ms  # also when there was nothing to write
                if not closing:
                    self.importer.go_on()
                    self.names.load()

    def take(self, key, values, seen, read_at, timed, kinds):
        """One observation, taken apart into rows."""
        switches = set()
        try:
            current, units = convert_all({} if values is None or values is SAME else
                                         flatten(redact(values), switches=switches))
        except Exception:  # one odd plugin must not stop the others from being recorded
            LOG.exception("Could not take the values of %s apart", key[0])
            return
        if values is None:
            self.leave(key)
            return
        (self.untimed.discard if timed else self.untimed.add)(key[0])
        started, advanced = self.read(key[0], read_at)
        renewed = False  # whether items may have become another kind
        before = self.last.get(key, {})
        if key[1] == "monitors" and values is not SAME:
            renewed = self.known_kinds.get(key[0], (None,))[0] != kinds
            if renewed:
                self.known_kinds[key[0]] = kinds, {}
                self.numbers.pop(key, None)
            current = {item: value for item, value in current.items() if self.kind(key, item) != "off"}
        said = self.units.get(key, {})
        if values is not SAME:
            self.units[key] = units
        if started:
            self.repeat(key[0], started, but=None if values is SAME else key[1])
        self.read_again(key[0], advanced, current if values is not SAME and key[1] == "monitors" else {})
        if values is SAME:
            return
        groups = self.groups[key[0]]
        changed = {item: value for item, value in current.items()
                   if before.get(item) != value
                   or value is not None and (renewed or group_of(item, groups) in started)}
        changed.update(dict.fromkeys(before.keys() - current.keys()))
        changed.update((item, value) for item, value in current.items()
                       if value is not None and units.get(item) != said.get(item))
        units.update((item, said[item]) for item, value in changed.items() if value is None and item in said)
        self.switches[key] = switches
        self.put(key, changed)
        self.last[key] = {item: value for item, value in current.items() if value is not None}

    def close(self):
        self.flush(closing=True)
        self.store.close()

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
                self.place((device_id, "monitors"), item, group, "series")
                self.batch.samples[device_id, item, self.readings[device_id, group].until] = number

    def read(self, device_id, read_at):
        """Extend the periods in which the groups of items were read.

        Returns the groups with a new period, and all that were read since the last time.
        """
        self.groups[device_id] = tuple(sorted(read_at))
        started, advanced = set(), set()
        for group, at in read_at.items():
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
            self.batch.periods[device_id, group, reading.start] = reading.until, reading.usual
        return started, advanced

    def repeat(self, device_id, started, but=None):
        """Write unchanged values again in a new period: what they did in the gap before it is not known."""
        for part in ("monitors", "state"):
            if part != but:
                self.put((device_id, part), {
                    item: value for item, value in self.last.get((device_id, part), {}).items()
                    if group_of(item, self.groups[device_id]) in started})

    def put(self, key, values):
        """Queue rows, each at the time its item was read."""
        device_id, part = key
        groups, times = self.groups.get(device_id, ()), {}
        for item, value in values.items():
            group = group_of(item, groups)
            if group not in times:
                times[group] = self.moment(device_id, part, group)
            self.row(key, item, group, value, times[group])

    def place(self, key, item, group, kind):
        """Name the series the next row of an item belongs to."""
        place = group, kind, self.units.get(key, {}).get(item, "")
        known = self.batch.series.get((key[0], item))
        if known is not None and known[2] != place[2]:  # another unit: another series, so another batch
            self.store.add(self.batch)
            self.batch = Batch()
        self.batch.series[key[0], item] = place

    def row(self, key, item, group, value, at):
        numbers = self.numbers.setdefault(key, {})
        number = None if key[0] in self.untimed else \
            reading_of(value, self.kind(key, item), item in self.switches.get(key, ()))
        if number is not None:
            numbers[item] = number
            self.place(key, item, group, "series")
            self.batch.samples[key[0], item, at] = number
        else:  # a series only gets this row when it is gone, and stays one
            was_number = numbers.pop(item, None) is not None and value is None
            self.place(key, item, group, "series" if was_number else "change")
            self.batch.changes[key[0], item, at] = value

    def moment(self, device_id, part, group):
        """The time for rows of a group: when it was read."""
        at = self.readings[device_id, group].until
        last = self.written.get((device_id, part, group))
        if last is not None and at <= last:
            # Changed without being read again, for example by an operator or because reading fails now:
            # the node noticed when it looked at the other values.
            other = self.readings.get((device_id, ""))
            at = max(last + 1, other.until if other else 0)
        self.written[device_id, part, group] = at
        return at

    def leave(self, key):
        """The device cannot be seen any more: its values are unknown right after they were last read."""
        device_id, part = key
        for group in self.groups.get(device_id, ()):
            reading = self.readings[device_id, group]
            reading.closed = True
            self.written[key + (group,)] = max(reading.until, self.written.get(key + (group,), 0)) + 1
        for item in self.last.pop(key, {}):
            group = group_of(item, self.groups.get(device_id, ()))
            self.row(key, item, group, None, self.written[key + (group,)])

    # ----- the past of single values -----

    def past(self, device_id, items, start, end, exact=False, step=0, column="mean"):
        """[(from, until, {item: value})] of the items and what is below them, in seconds and in order.

        Times without a record are left out, and so is everything when none of the items is known.
        Numbers are in units without a prefix.

        exact: also leave out where single readings are missing, too few to end a period.
        step: for long times, take one value per step (ms, whole minutes) from the minutes, which are kept
        for longer than the readings: their mean, low or high, as column says.
        """
        start, end = round(start * 1000), round(end * 1000)
        events = []  # (when, item, value or None)
        with self.store.session() as run:
            names = {}
            for item in items:
                names.update((series, (item, unit)) for series, item, unit in run("""SELECT series, item, unit
                    FROM series WHERE device_id = ?
                    AND (item = ? OR substr(item, 1, length(CAST(? AS text)) + 1) = CAST(? AS text) || '/')""",
                    (device_id, item, item, item)))
            periods = {}
            for group, since, until, interval in run("""SELECT read_group, from_ms, until_ms, interval_ms
                    FROM read_period WHERE device_id = ? AND from_ms < ? ORDER BY from_ms""",
                    (device_id, end)) if names else ():
                periods.setdefault(group, []).append((since, until, interval))
            starts, stops = {}, {}  # the groups of an item -> when it was no longer read
            for series, (item, unit) in names.items():
                groups = tuple(sorted((group for group in periods if group_of(item, (group,)) is not None),
                                      key=len, reverse=True))
                if groups not in stops:
                    # Changes can be noticed while the group is not read, as long as the node sees the device.
                    stops[groups] = {*unread([periods[group] for group in groups], self.until or end),
                                     *unread([periods.get("", [])], self.until or end)}
                    starts[groups] = begun([periods[group] for group in groups], periods.get("", []), self.until or end)
                events += [(at, item, None) for at in stops[groups] if start < at < end]
                # What it was at the start, if it was being read then, and everything after that.
                since = max((at for at in stops[groups] if at <= start), default=0)
                for table, columns in (("change", "at_ms, number, text"), ("sample", "at_ms, value, NULL")):
                    if step and table == "sample":
                        rows = self.steps(run, series, since, start, end, step, column)
                        rows = at_starts(rows, step, sorted(starts[groups]), sorted(stops[groups]))
                    else:
                        rows = run(f"""SELECT {columns} FROM {table} WHERE series = ? AND at_ms >= ? AND at_ms < ?
                            ORDER BY at_ms DESC LIMIT 1""", (series, since, start))
                        which, parameters = "series = ? AND at_ms >= ? AND at_ms < ?", (series, start, end)
                        if step:  # the last change in each step
                            which = f"""series = ? AND at_ms IN (SELECT max(at_ms) FROM {table} WHERE {which}
                                GROUP BY at_ms / {step})"""
                            parameters = series, *parameters
                        rows += run(f"SELECT {columns} FROM {table} WHERE {which}", parameters)
                        if exact and table == "sample":
                            # Those around it as well: a short time alone does not tell the usual interval.
                            around = [row[0] for order, side, limits in (
                                ("DESC", "at_ms >= ? AND at_ms < ?", (since, start)), ("ASC", "at_ms >= ?", (end,)))
                                for row in run(f"SELECT at_ms FROM sample WHERE series = ? AND {side}"
                                               f" ORDER BY at_ms {order} LIMIT {AROUND}", (series, *limits))]
                            events += [(at, item, None) for at in missed(
                                {*around, *(row[0] for row in rows)}, min(end, self.until or end)) if at < end]
                    if unit or not rows:
                        events += [(at, item, number if text is None else text) for at, number, text in rows]
                        continue
                    past = Past(item, run("""SELECT at_ms, text FROM change JOIN series USING (series)
                        WHERE device_id = ? AND item = ? AND at_ms < ? ORDER BY at_ms""",
                        (device_id, beside(item), end)) if beside(item) else ())
                    events += [(at, item, past(at, number if text is None else text)[0]) for at, number, text in rows]
        # A value from the moment it was given up counts.
        events.sort(key=lambda event: (event[0], event[2] is not None))
        found, values = [], {}
        for index, (at, item, value) in enumerate(events):
            if value is None:
                values.pop(item, None)
            else:
                values[item] = value
            at, after = max(at, start), events[index + 1][0] if index + 1 < len(events) else end
            if after > at and values:
                if found and found[-1][1] == at / 1000 and found[-1][2] == values:
                    found[-1] = found[-1][0], after / 1000, found[-1][2]
                    continue
                found.append((at / 1000, after / 1000, dict(values)))
        return found

    def steps(self, run, series, since, start, end, step, column):
        """[(at, number, None)] with one number per step, from the minutes and what is not summed up yet."""
        table, first = self.store.database.all_minutes, start // step * step
        inside = "series = ? AND at_ms >= ? AND at_ms < ?"
        total = {"mean": "sum(mean * reads) / sum(reads)", "low": "min(low)", "high": "max(high)"}[column]
        rows = run(f"SELECT at_ms, {column}, NULL FROM {table} WHERE {inside} ORDER BY at_ms DESC LIMIT 1",
                   (series, since, first))
        rows += run(f"""SELECT at_ms / {step} * {step}, {total}, NULL FROM {table} WHERE {inside}
            GROUP BY at_ms / {step} * {step}""", (series, first, end))
        last = run(f"SELECT max(at_ms) FROM {table} WHERE {inside}", (series, first, end))[0][0]
        total = {"mean": "avg(value)", "low": "min(value)", "high": "max(value)"}[column]
        rows += run(f"SELECT min(at_ms), {total}, NULL FROM sample WHERE {inside} GROUP BY at_ms / {step}",
                    (series, first if last is None else last + MINUTE, end))
        return rows


def missed(times, end):
    """[when a value was given up, in ms] where readings are missing between the times of the readings."""
    times = sorted(times)
    waits = [after - before for before, after in zip(times, times[1:])]
    if len(waits) < 3:
        return []
    usual = median_low(waits)
    longest = max(MISSED, 3 * usual)
    return [at + usual for at, wait in zip(times, [*waits, max(0, end - times[-1])]) if wait > longest]


def begun(groups, others, newest):
    """{when a value was read again, in ms}, for the same arguments as unread().

    others: the periods of what is read with nothing else. The end of one also ends the values of
    groups that go on being read, so its start is one for those as well.
    """
    found, limit = set(), None
    for periods in groups:
        found |= {since for since, _, _ in periods if limit is None or since < limit}
        if periods:
            limit = periods[0][0] if limit is None else min(limit, periods[0][0])
    starts, stops = sorted(found), sorted(unread(groups, newest))
    return found | {since for since, _, _ in others if being_read(since, starts, stops)}


def being_read(at, starts, stops):
    start, stop = bisect_right(starts, at), bisect_right(stops, at)
    return bool(start) and (not stop or starts[start - 1] >= stops[stop - 1])


def at_starts(rows, step, starts, stops):
    """Rows for whole steps, moved to when reading began if that was within the step."""
    found = []
    for at, number, text in rows:
        within = starts[bisect_right(starts, at):bisect_right(starts, at + step - 1)]
        if not within or being_read(at, starts, stops):
            found.append((at, number, text))
        found += [(since, number, text) for since in within]
    return found


def unread(groups, newest):
    """[when a value was no longer read, in ms] from the periods of its groups.

    groups: [(from, until, interval)] by group in order of time, the longest name first. Before a group
    had a period of its own, its items were read with the next one. newest: how far the records go; a
    period that ended just before that may only be waiting for its next reading.
    """
    found, limit = [], None
    for periods in groups:
        reached = None  # further than the period itself, when the clock was set back
        for index, (since, until, interval) in enumerate(periods):
            if limit is not None and since >= limit:
                break
            reached = until if reached is None else max(reached, until)
            stop, following = reached + 1, periods[index + 1][0] if index + 1 < len(periods) else None
            if following is None and stop + longest_wait(interval) >= newest:
                stop = max(stop, newest)
            if (following is None or following > stop) and (limit is None or stop < limit):
                found.append(stop)
        if periods:
            limit = periods[0][0] if limit is None else min(limit, periods[0][0])
    return found
