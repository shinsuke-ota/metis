"""Scaler snapshots taken at run start and stop, replacing the earlier scrdump.sh.

Each snapshot is one JSON document in the layout of metis_fastapi's
/scaler/read/data ({"header": {...}, "payload": {"<IP>-<n>": {...}}}). It is
kept in the node database and, when a directory is configured, also written as
``scaler.txt.run<number>.<stage>.<YYYYmmdd_HHMMSS>`` as scrdump.sh did.
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS run_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    run_number TEXT NOT NULL,
    stage TEXT NOT NULL,
    status INTEGER NOT NULL,
    file TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS run_snapshots_run ON run_snapshots (run_number);
"""


def database():
    return Path(os.getenv("NODE_DB", "node.sqlite3"))


def file_name(run_number, stage, at):
    try:
        number = f"{int(run_number):06d}"
    except (TypeError, ValueError):
        number = str(run_number or "unknown")
    return f"scaler.txt.run{number}.{stage}.{at.strftime('%Y%m%d_%H%M%S')}"


def save(run_number, stage, content, directory=""):
    """Store one snapshot; returns (row as dict, error writing the file or '')."""
    at = datetime.now().astimezone()
    text = json.dumps(content, separators=(",", ":"))
    path, error = "", ""
    if directory:
        target = Path(directory) / file_name(run_number, stage, at)
        try:
            target.write_text(text + "\n", encoding="utf-8")
            path = str(target)
        except OSError as exc:
            error = f"{target} に書けません: {exc}"
    with closing(sqlite3.connect(database(), timeout=5)) as db, db:
        db.executescript(SCHEMA)
        cursor = db.execute(
            "INSERT INTO run_snapshots (at, run_number, stage, status, file, content) VALUES (?, ?, ?, ?, ?, ?)",
            (at.isoformat(timespec="milliseconds"), "" if run_number is None else str(run_number), stage,
             content["header"]["status"], path, text))
        row_id = cursor.lastrowid
    return {"id": row_id, "at": at.isoformat(timespec="milliseconds"), "run_number": run_number, "stage": stage,
            "status": content["header"]["status"], "message": content["header"]["message"], "file": path}, error


def query(limit=20, run_number=None, with_content=True):
    with closing(sqlite3.connect(database(), timeout=5)) as db:
        db.executescript(SCHEMA)
        sql = "SELECT id, at, run_number, stage, status, file, content FROM run_snapshots"
        values = []
        if run_number is not None:
            sql += " WHERE run_number = ?"
            values.append(str(run_number))
        sql += " ORDER BY id DESC LIMIT ?"
        values.append(limit)
        rows = db.execute(sql, values).fetchall()
    result = []
    for row_id, at, number, stage, status, path, text in rows:
        content = json.loads(text)
        entry = {"id": row_id, "at": at, "run_number": number, "stage": stage, "status": status, "file": path,
                 "message": content["header"]["message"], "keys": sorted(content["payload"])}
        if with_content:
            entry["content"] = content
        result.append(entry)
    return result
