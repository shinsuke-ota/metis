"""Who did what and when: a local SQLite log of operations and plugin actions.

Two kinds of entries share one table in the node database:

* ``request``: an operation received by this node's HTTP API, with the operator
  name the client gave and the client address. The node a person talks to is the
  one that knows who they are, so the entry is written there even when the
  device belongs to a descendant node.
* ``action``: something a device plugin did on its own account, such as the
  NestDAQ plugin publishing a state change or incrementing the run number.
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS operation_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    kind TEXT NOT NULL,
    device_id TEXT NOT NULL,
    operation TEXT NOT NULL,
    parameters TEXT NOT NULL,
    operator TEXT NOT NULL DEFAULT '',
    client TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS operation_log_at ON operation_log (at);
"""
MAX_DETAIL = 2000


def database():
    return Path(os.getenv("NODE_DB", "node.sqlite3"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def record(kind, device_id, operation, parameters=None, *, operator="", client="",
           outcome="ok", detail=""):
    """Append one entry; returns it. Never raises for a full or locked disk."""
    entry = {"at": now(), "kind": kind, "device_id": device_id, "operation": operation,
             "parameters": parameters or {}, "operator": operator or "", "client": client or "",
             "outcome": outcome, "detail": detail if isinstance(detail, str) else json.dumps(detail,
                                                                                            default=str)}
    entry["detail"] = entry["detail"][:MAX_DETAIL]
    try:
        with closing(sqlite3.connect(database(), timeout=5)) as db, db:
            db.executescript(SCHEMA)
            db.execute(
                "INSERT INTO operation_log (at, kind, device_id, operation, parameters, operator, client,"
                " outcome, detail) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (entry["at"], kind, device_id, operation, json.dumps(entry["parameters"], default=str),
                 entry["operator"], entry["client"], outcome, entry["detail"]))
    except sqlite3.Error:
        import logging
        logging.getLogger("metis.operation_log").exception("could not write operation log: %s", entry)
    return entry


def query(limit=100, device_id=None, since=None):
    with closing(sqlite3.connect(database(), timeout=5)) as db:
        db.executescript(SCHEMA)
        sql = "SELECT id, at, kind, device_id, operation, parameters, operator, client, outcome, detail" \
              " FROM operation_log"
        conditions, values = [], []
        if device_id:
            conditions.append("device_id = ?")
            values.append(device_id)
        if since:
            conditions.append("at >= ?")
            values.append(since)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC LIMIT ?"
        values.append(limit)
        rows = db.execute(sql, values).fetchall()
    names = ("id", "at", "kind", "device_id", "operation", "parameters", "operator", "client", "outcome",
             "detail")
    entries = [dict(zip(names, row)) for row in rows]
    for entry in entries:
        entry["parameters"] = json.loads(entry["parameters"])
    return entries
