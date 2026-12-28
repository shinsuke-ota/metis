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
import re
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
MASK = "***"
# Parameter names whose values are secrets, whatever the plugin. A manifest can also mark a property
# "writeOnly": true (as iseg's password is), which the node passes in as the operation's schema.
SECRET_NAME = re.compile(r"pass(word|wd|phrase)?$|^pw$|secret|token|api[_-]?key|credential|private[_-]?key"
                         r"|auth(orization)?$", re.IGNORECASE)
# user:password@ inside a URL, e.g. redis://:pw@host or wss://user:pw@host
URL_PASSWORD = re.compile(r"(?P<head>\b[a-z][a-z0-9+.-]*://[^\s/@:]*:)[^\s/@]+(?=@)", re.IGNORECASE)


def write_only(schema):
    """Property names marked writeOnly anywhere in a JSON schema."""
    names = set()
    if isinstance(schema, dict):
        for name, sub in (schema.get("properties") or {}).items():
            if isinstance(sub, dict) and sub.get("writeOnly"):
                names.add(name)
        for key in ("properties", "items", "additionalProperties"):
            value = schema.get(key)
            children = value.values() if key == "properties" and isinstance(value, dict) else [value]
            for child in children:
                names |= write_only(child)
    return names


def mask_text(text):
    return URL_PASSWORD.sub(lambda match: match.group("head") + MASK, text)


def redact(value, hidden=frozenset()):
    """A copy of value with secret parameters replaced by "***" and URL passwords masked."""
    if isinstance(value, dict) and isinstance(value.get("field"), str) and SECRET_NAME.search(value["field"]) \
            and value.get("value") not in ("", None):
        # {"field": "password", "value": ...}: a key/value pair passed as data (e.g. NestDAQ parameters)
        value = {**value, "value": MASK}
    if isinstance(value, dict):
        return {key: (MASK if value[key] not in ("", None) else value[key])
                if isinstance(key, str) and (key in hidden or SECRET_NAME.search(key))
                else redact(value[key], hidden) for key in value}
    if isinstance(value, list):
        return [redact(item, hidden) for item in value]
    if isinstance(value, str):
        return mask_text(value)
    return value


def database():
    return Path(os.getenv("NODE_DB", "node.sqlite3"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def record(kind, device_id, operation, parameters=None, *, operator="", client="",
           outcome="ok", detail="", schema=None):
    """Append one entry; returns it. Never raises for a full or locked disk.

    Secrets never reach the database: see redact(). schema is the operation's parameter schema.
    """
    hidden = write_only(schema)
    if not isinstance(detail, str):
        detail = json.dumps(redact(detail, hidden), default=str, ensure_ascii=False)
    entry = {"at": now(), "kind": kind, "device_id": device_id, "operation": operation,
             "parameters": redact(parameters or {}, hidden), "operator": operator or "", "client": client or "",
             "outcome": outcome, "detail": mask_text(detail)[:MAX_DETAIL]}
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
        # Entries written before redaction existed are masked on the way out as well.
        entry["parameters"] = redact(json.loads(entry["parameters"]))
        entry["detail"] = mask_text(entry["detail"])
    return entries


def redact_parameters(entries):
    """NestDAQ parameter hashes for display: fields named like secrets are masked."""
    return [{**entry, "fields": {field: MASK if SECRET_NAME.search(field) and value else mask_text(value)
                                 for field, value in entry["fields"].items()}} for entry in entries]


def scrub(path=None):
    """Rewrite stored entries with secrets masked; returns how many rows changed.

    Masking happens on every read anyway; this removes old plain text from the file itself.
    """
    changed = 0
    with closing(sqlite3.connect(path or database(), timeout=5)) as db, db:
        db.executescript(SCHEMA)
        for row_id, parameters, detail in db.execute(
                "SELECT id, parameters, detail FROM operation_log").fetchall():
            clean = (json.dumps(redact(json.loads(parameters)), default=str), mask_text(detail))
            if clean != (parameters, detail):
                db.execute("UPDATE operation_log SET parameters = ?, detail = ? WHERE id = ?", (*clean, row_id))
                changed += 1
    if changed:
        with closing(sqlite3.connect(path or database(), timeout=5)) as db:
            db.execute("VACUUM")  # drop the old pages that still hold the plain text
    return changed


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] != ["--scrub"]:
        sys.exit("usage: NODE_DB=<data-dir>/node.sqlite3 python operation_log.py --scrub")
    print(f"{scrub()} 件の記録から秘密の値を消しました: {database()}")
