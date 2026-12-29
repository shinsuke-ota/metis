"""Where the monitor history is kept: an SQLite file, or PostgreSQL with TimescaleDB.

Both have the same tables, with times in ms since the epoch:

  series       number, device, item, group of items read together, and kind
  sample       one row per reading of a number (kind "series"), kept for KEEP_DAYS
  sample_1m    mean, lowest and highest value and number of readings per minute, kept
  change       values that are written when they change (kind "change"); both columns NULL: gone
  read_period  when each group of items was being read

value_history.py decides what is written and hands it over in batches. What cannot be written waits
in a file next to the node's own database and is written, oldest first, when the database is back.
"""
import json
import logging
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path
from threading import Lock
from time import monotonic, time
from urllib.parse import parse_qs, urlsplit

LOG = logging.getLogger(__name__)
MINUTE, HOUR, DAY = 60_000, 3_600_000, 86_400_000  # ms
KEEP_DAYS = 31
LOOK_BACK = 3 * DAY  # how far TimescaleDB looks for changes when it sums up minutes by itself
WAITING_MAX = 4_000_000_000  # bytes of the waiting file; 10 AMANEQ need about 0.1 GB per hour
PATIENCE = 4  # seconds one flush may spend on what has been waiting
VIEWS = """
CREATE VIEW sample_log AS SELECT device_id, item, at_ms, value FROM sample JOIN series USING (series);
CREATE VIEW minute_log AS SELECT device_id, item, at_ms, mean, low, high, reads
    FROM sample_1m JOIN series USING (series);
CREATE VIEW change_log AS SELECT device_id, item, at_ms, number, text FROM change JOIN series USING (series);
"""


def is_postgres(target):
    return target.startswith(("postgresql://", "postgres://"))


def check_target(target):
    """Refuse a destination that would show a password to everyone who opens the settings."""
    if "\x00" in target:
        raise ValueError("保存先が無効です")
    if is_postgres(target):
        parsed = urlsplit(target)
        if parsed.password or "password" in parse_qs(parsed.query):
            raise ValueError("パスワードは保存先に書かず、このノードを動かす利用者の ~/.pgpass に書いてください")
    elif "://" in target:
        raise ValueError("保存先は postgresql://… か、SQLite ファイルのパスで指定してください")


class Batch:
    """What is written together."""

    def __init__(self):
        self.series = {}  # (device, item) -> (group, kind)
        self.samples = {}  # (device, item, at) -> number
        self.changes = {}  # (device, item, at) -> number, text or None
        self.periods = {}  # (device, group, from) -> (until, interval)

    def __bool__(self):
        return bool(self.samples or self.changes or self.periods)

    def pack(self):
        return zlib.compress(json.dumps([[[*key, *(value if isinstance(value, (tuple, list)) else (value,))]
                                          for key, value in part.items()]
                                         for part in (self.series, self.samples, self.changes, self.periods)],
                                        separators=(",", ":")).encode(), 1)

    @classmethod
    def unpack(cls, data):
        batch = cls()
        series, samples, changes, periods = json.loads(zlib.decompress(data))
        batch.series = {(row[0], row[1]): (row[2], row[3]) for row in series}
        batch.samples = {tuple(row[:3]): row[3] for row in samples}
        batch.changes = {tuple(row[:3]): row[3] for row in changes}
        batch.periods = {tuple(row[:3]): (row[3], row[4]) for row in periods}
        return batch


def number_and_text(value):
    """The two columns of a change."""
    if value is None or isinstance(value, str):
        return None, value
    return float(value), None


class SqliteDatabase:
    errors = (sqlite3.Error, OSError)
    refused = ()  # errors that writing the same batch again would only repeat
    SCHEMA = """
CREATE TABLE IF NOT EXISTS series (
    series INTEGER PRIMARY KEY, device_id TEXT NOT NULL, item TEXT NOT NULL, read_group TEXT NOT NULL,
    kind TEXT NOT NULL, UNIQUE (device_id, item)
);
CREATE TABLE IF NOT EXISTS sample (
    series INTEGER NOT NULL, at_ms INTEGER NOT NULL, value REAL NOT NULL, PRIMARY KEY (series, at_ms)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS sample_1m (
    series INTEGER NOT NULL, at_ms INTEGER NOT NULL, mean REAL NOT NULL, low REAL NOT NULL, high REAL NOT NULL,
    reads INTEGER NOT NULL, PRIMARY KEY (series, at_ms)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS change (
    series INTEGER NOT NULL, at_ms INTEGER NOT NULL, number REAL, text TEXT, PRIMARY KEY (series, at_ms)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS read_period (
    device_id TEXT NOT NULL, read_group TEXT NOT NULL, from_ms INTEGER NOT NULL, until_ms INTEGER NOT NULL,
    interval_ms INTEGER, PRIMARY KEY (device_id, read_group, from_ms)
) WITHOUT ROWID;
""" + VIEWS.replace("CREATE VIEW", "CREATE VIEW IF NOT EXISTS")
    MINUTES = """INSERT OR {} INTO sample_1m (series, at_ms, mean, low, high, reads)
        SELECT series, at_ms / 60000 * 60000, avg(value), min(value), max(value), count(*) FROM sample"""

    def __init__(self, path):
        self.path = path
        self.db = None
        self.known = {}  # (device, item) -> (series, group, kind)
        self.touched = set()  # (series, minute) to be summed up
        self.tidied = 0

    def open(self):
        if self.db is not None:
            return
        db = sqlite3.connect(self.path, timeout=5, check_same_thread=False)
        try:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute("PRAGMA synchronous = NORMAL")
            db.executescript(self.SCHEMA)
            with db:  # minutes that were not finished when the node stopped
                for series, last in db.execute("""SELECT series, (SELECT max(at_ms) FROM sample_1m m
                        WHERE m.series = s.series) FROM series s""").fetchall():
                    db.execute(self.MINUTES.format("REPLACE") + " WHERE series = ? AND at_ms >= ? GROUP BY 1, 2",
                               (series, last or 0))
        except BaseException:
            db.close()
            raise
        self.db = db

    def close(self):
        db, self.db, self.known = self.db, None, {}
        if db is not None:
            db.close()

    def number(self, key, group, kind):
        known = self.known.get(key)
        if known is None:
            known = self.db.execute("SELECT series, read_group, kind FROM series WHERE device_id = ? AND item = ?",
                                    key).fetchone()
        if known is None:
            self.db.execute("INSERT INTO series (device_id, item, read_group, kind) VALUES (?, ?, ?, ?)",
                            (*key, group, kind))
            known = (self.db.execute("SELECT last_insert_rowid()").fetchone()[0], group, kind)
        elif known[1:] != (group, kind):
            self.db.execute("UPDATE series SET read_group = ?, kind = ? WHERE series = ?", (group, kind, known[0]))
            known = known[0], group, kind
        self.known[key] = known
        return known[0]

    def write(self, batch):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            numbers = {key: self.number(key, *place) for key, place in batch.series.items()}
            samples = sorted((numbers[device, item], at, value) for (device, item, at), value in batch.samples.items())
            self.db.executemany("INSERT OR IGNORE INTO sample VALUES (?, ?, ?)", samples)
            self.db.executemany("INSERT OR REPLACE INTO change VALUES (?, ?, ?, ?)", [
                (numbers[device, item], at, *number_and_text(value))
                for (device, item, at), value in batch.changes.items()])
            self.db.executemany("""INSERT INTO read_period VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (device_id, read_group, from_ms) DO UPDATE SET
                until_ms = max(until_ms, excluded.until_ms), interval_ms = excluded.interval_ms""",
                [(*period, *reached) for period, reached in batch.periods.items()])
        self.touched.update((series, at // MINUTE * MINUTE) for series, at, _ in samples)

    def tidy(self, now_ms):
        """Sum up finished minutes, and once an hour remove what is older than KEEP_DAYS."""
        oldest = now_ms - KEEP_DAYS * DAY
        done = {(series, at) for series, at in self.touched if at + MINUTE <= now_ms}
        with self.db:
            # A minute whose samples have been removed already keeps the mean it has.
            for conflict, minutes in (("REPLACE", [one for one in done if one[1] >= oldest]),
                                      ("IGNORE", [one for one in done if one[1] < oldest])):
                self.db.executemany(self.MINUTES.format(conflict) + """ WHERE series = ? AND at_ms >= ? AND at_ms < ?
                    GROUP BY 1, 2""", [(series, at, at + MINUTE) for series, at in sorted(minutes)])
        self.touched -= done
        if now_ms - self.tidied >= HOUR:
            self.tidied = now_ms
            for series, in self.db.execute("SELECT series FROM series").fetchall():
                with self.db:  # one at a time, so that a long clean-up does not hold up the readers
                    self.db.execute("DELETE FROM sample WHERE series = ? AND at_ms < ?", (series, oldest // MINUTE * MINUTE))


class PostgresDatabase:
    """TimescaleDB compresses, sums up minutes and removes old samples by itself."""
    SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE TABLE IF NOT EXISTS series (
    series integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, device_id text NOT NULL, item text NOT NULL,
    read_group text NOT NULL, kind text NOT NULL, UNIQUE (device_id, item)
);
CREATE TABLE IF NOT EXISTS change (
    series integer NOT NULL, at_ms bigint NOT NULL, number double precision, text text, PRIMARY KEY (series, at_ms)
);
CREATE TABLE IF NOT EXISTS read_period (
    device_id text NOT NULL, read_group text NOT NULL, from_ms bigint NOT NULL, until_ms bigint NOT NULL,
    interval_ms bigint, PRIMARY KEY (device_id, read_group, from_ms)
);
CREATE TABLE IF NOT EXISTS sample (series integer NOT NULL, at_ms bigint NOT NULL, value double precision NOT NULL);
SELECT create_hypertable('sample', by_range('at_ms', {HOUR}), create_default_indexes => false, if_not_exists => true);
CREATE OR REPLACE FUNCTION metis_now_ms() RETURNS bigint LANGUAGE sql STABLE
    AS 'SELECT (extract(epoch FROM now()) * 1000)::bigint';
SELECT set_integer_now_func('sample', 'metis_now_ms', replace_if_exists => true);
CREATE UNIQUE INDEX IF NOT EXISTS sample_key ON sample (series, at_ms);
ALTER TABLE sample SET (timescaledb.compress, timescaledb.compress_segmentby = 'series',
    timescaledb.compress_orderby = 'at_ms');
SELECT add_compression_policy('sample', {2 * HOUR}::bigint, schedule_interval => interval '1 hour', if_not_exists => true);
SELECT add_retention_policy('sample', {KEEP_DAYS * DAY}::bigint, if_not_exists => true);
CREATE MATERIALIZED VIEW IF NOT EXISTS sample_1m
    WITH (timescaledb.continuous, timescaledb.materialized_only = false) AS
    SELECT series, time_bucket({MINUTE}::bigint, at_ms) AS at_ms, avg(value) AS mean, min(value) AS low,
        max(value) AS high, count(*) AS reads FROM sample GROUP BY 1, 2 WITH NO DATA;
SELECT add_continuous_aggregate_policy('sample_1m', start_offset => {LOOK_BACK}::bigint, end_offset => {2 * MINUTE}::bigint,
    schedule_interval => interval '5 minutes', if_not_exists => true);
ALTER MATERIALIZED VIEW sample_1m SET (timescaledb.compress = true);
SELECT add_compression_policy('sample_1m', {7 * DAY}::bigint, if_not_exists => true);
""" + VIEWS.replace("CREATE VIEW", "CREATE OR REPLACE VIEW")

    def __init__(self, target):
        import psycopg  # only nodes that write to PostgreSQL need it
        self.psycopg = psycopg
        self.errors = (psycopg.Error, OSError)
        self.refused = (psycopg.DataError,)
        self.target = target
        self.db = None
        self.known = {}

    def open(self):
        if self.db is not None and not self.db.closed:
            return
        self.known = {}
        # Without a limit a lost machine would hold the connection for hours.
        db = self.psycopg.connect(self.target, autocommit=True, connect_timeout=3, keepalives_idle=10,
                                  keepalives_interval=5, keepalives_count=3, tcp_user_timeout=20_000,
                                  options="-c statement_timeout=60000 -c client_min_messages=warning")
        try:
            # The last statements of the schema make the views, so with these it is complete.
            if db.execute("SELECT to_regclass('change_log')").fetchone()[0] is None:
                for statement in self.SCHEMA.split(";\n"):
                    if statement.strip():
                        db.execute(statement)
        except BaseException:
            db.close()
            raise
        self.db = db

    def close(self):
        db, self.db, self.known = self.db, None, {}
        if db is not None:
            db.close()

    def numbers(self, series):
        new = {key: place for key, place in series.items() if self.known.get(key, (None,))[1:] != place}
        if new:
            columns = [list(column) for column in zip(*((*key, *place) for key, place in new.items()))]
            self.db.execute("""UPDATE series s SET read_group = n.read_group, kind = n.kind
                FROM unnest(%s::text[], %s::text[], %s::text[], %s::text[]) n (device_id, item, read_group, kind)
                WHERE s.device_id = n.device_id AND s.item = n.item""", columns)
            self.db.execute("""INSERT INTO series (device_id, item, read_group, kind)
                SELECT * FROM unnest(%s::text[], %s::text[], %s::text[], %s::text[]) n (device_id, item, read_group, kind)
                WHERE NOT EXISTS (SELECT 1 FROM series s WHERE s.device_id = n.device_id AND s.item = n.item)
                ON CONFLICT DO NOTHING""", columns)
            for device, item, number in self.db.execute("""SELECT device_id, item, series FROM series
                    JOIN unnest(%s::text[], %s::text[]) n (device_id, item) USING (device_id, item)""", columns[:2]):
                self.known[device, item] = number, *new[device, item]
        return self.known

    def write(self, batch):
        batch = without_nul(batch)
        with self.db.transaction():
            known = self.numbers(batch.series)
            samples = [(known[device, item][0], at, value) for (device, item, at), value in batch.samples.items()]
            changes = [(known[device, item][0], at, *number_and_text(value))
                       for (device, item, at), value in batch.changes.items()]
            periods = [(*period, *reached) for period, reached in batch.periods.items()]
            for rows, statement in (
                    (samples, """INSERT INTO sample SELECT * FROM unnest(%s::int[], %s::bigint[], %s::float8[])
                        ON CONFLICT DO NOTHING"""),
                    (changes, """INSERT INTO change SELECT * FROM unnest(%s::int[], %s::bigint[], %s::float8[], %s::text[])
                        ON CONFLICT (series, at_ms) DO UPDATE SET number = excluded.number, text = excluded.text"""),
                    (periods, """INSERT INTO read_period
                        SELECT * FROM unnest(%s::text[], %s::text[], %s::bigint[], %s::bigint[], %s::bigint[])
                        ON CONFLICT (device_id, read_group, from_ms) DO UPDATE SET interval_ms = excluded.interval_ms,
                            until_ms = greatest(read_period.until_ms, excluded.until_ms)""")):
                if rows:
                    self.db.execute(statement, [list(column) for column in zip(*rows)])
        self.sum_up_late({at // MINUTE * MINUTE for _, at, _ in samples})

    def sum_up_late(self, minutes):
        """Sum up minutes that TimescaleDB no longer looks at, after a long time without the database.

        If this fails, so does writing the batch, which is then written again. Minutes at the end of
        KEEP_DAYS are left alone: with some of their samples removed already, the sum would be wrong.
        """
        now_ms = int(time() * 1000)
        late = sorted(at for at in minutes if now_ms - (KEEP_DAYS - 1) * DAY <= at < now_ms - LOOK_BACK + HOUR)
        while late:
            start = end = late.pop(0)
            while late and late[0] == end + MINUTE:
                end = late.pop(0)
            self.db.execute("CALL refresh_continuous_aggregate('sample_1m', %s::bigint, %s::bigint)", (start, end + MINUTE))

    def tidy(self, now_ms):
        pass


def without_nul(batch):
    """PostgreSQL has no text with a NUL in it."""
    def clean(value):
        return value.replace("\x00", "") if isinstance(value, str) else value
    cleaned = Batch()
    for name in ("series", "samples", "changes", "periods"):
        setattr(cleaned, name, {tuple(map(clean, key)): tuple(map(clean, value)) if isinstance(value, tuple)
                                else clean(value) for key, value in getattr(batch, name).items()})
    return cleaned


class Waiting:
    """Batches in the order they came, in a file that outlives the node."""

    def __init__(self, path):
        self.path = Path(path)
        self.dropped = 0

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("CREATE TABLE IF NOT EXISTS waiting (id INTEGER PRIMARY KEY AUTOINCREMENT, batch BLOB NOT NULL)")
        return closing(db)

    def add(self, batches):
        with self.connect() as db, db:
            db.executemany("INSERT INTO waiting (batch) VALUES (?)", [(batch.pack(),) for batch in batches])
            size = db.execute("SELECT (SELECT page_count FROM pragma_page_count()) - freelist_count"
                              " FROM pragma_freelist_count()").fetchone()[0] * \
                db.execute("PRAGMA page_size").fetchone()[0]
            if size > WAITING_MAX:
                count = max(1, self.count(db) // 20)
                db.execute("DELETE FROM waiting WHERE id IN (SELECT id FROM waiting ORDER BY id LIMIT ?)", (count,))
                self.dropped += count
                LOG.error("%s is full: dropped the oldest %d batches", self.path, count)

    @staticmethod
    def count(db):
        return db.execute("SELECT count(*) FROM waiting").fetchone()[0]

    def __len__(self):
        if not self.path.exists():
            return 0
        with self.connect() as db:
            return self.count(db)

    def first(self):
        """(id, batch) of the oldest one, or None."""
        with self.connect() as db:
            row = db.execute("SELECT id, batch FROM waiting ORDER BY id LIMIT 1").fetchone()
        return row and (row[0], Batch.unpack(row[1]))

    def remove(self, number):
        with self.connect() as db:
            with db:
                db.execute("DELETE FROM waiting WHERE id = ?", (number,))
            if self.path.stat().st_size > 50_000_000 and not self.count(db):
                db.execute("VACUUM")


class HistoryStore:
    def __init__(self, target, waiting):
        """target: postgresql://… or the path of an SQLite file; waiting: the file for bad times."""
        check_target(target)
        self.target = target
        self.database = PostgresDatabase(target) if is_postgres(target) else SqliteDatabase(target)
        self.waiting = Waiting(waiting)
        self.queue = []
        self.left = len(self.waiting)
        self.error = ""
        self.written = None  # when the database last took something
        self.tidied = 0
        self.lock = Lock()

    def check(self):
        """Raise if the database cannot be used now."""
        with self.lock:
            self.database.open()

    def add(self, batch):
        if batch:
            self.queue.append(batch)

    def status(self):
        return {"target": self.target, "error": self.error, "waiting": self.left, "dropped": self.waiting.dropped,
                "written_at_ms": self.written}

    def flush(self):
        """Write what is there. Blocking, possibly for seconds: run it in a thread of its own."""
        with self.lock:
            batches, self.queue = self.queue, []
            try:
                if self.left:  # keep the order
                    self.waiting.add(batches)
                    self.left += len(batches)
                    batches = []
                    self.catch_up()
                while batches:
                    if not self.put(batches[0]):
                        self.waiting.add(batches)
                        self.left = len(self.waiting)
                        return
                    batches.pop(0)
                if self.database.db is not None and not self.error and time() - self.tidied >= 60:
                    self.tidied = time()
                    self.database.tidy(int(time() * 1000))
            except (sqlite3.Error, OSError) as error:
                # The waiting file itself, or tidying up. Keep in memory what is not in a file yet.
                LOG.exception("Could not keep the monitor history")
                self.error = str(error)
                self.queue = [*batches, *self.queue][-720:]  # an hour

    def catch_up(self):
        deadline = monotonic() + PATIENCE
        while self.left and monotonic() < deadline:
            found = self.waiting.first()
            if found is None:
                self.left = 0
            elif self.put(found[1]):
                self.waiting.remove(found[0])
                self.left -= 1
            else:
                return

    def put(self, batch):
        """Write one batch; False when the database is not there."""
        try:
            self.database.open()
            self.database.write(batch)
        except self.database.refused as error:
            LOG.exception("%s refused values; they are dropped", self.target)
            self.error = str(error)
            return True
        except self.database.errors as error:
            if not self.error:
                LOG.error("Could not write the monitor history to %s; values wait in %s: %s",
                          self.target, self.waiting.path, error)
            self.error = str(error).strip() or type(error).__name__
            try:
                self.database.close()
            except self.database.errors:
                pass
            return False
        if self.error:
            LOG.warning("Writing the monitor history to %s works again", self.target)
        self.error, self.written = "", int(time() * 1000)
        return True

    def close(self):
        self.flush()
        with self.lock:
            self.database.close()
