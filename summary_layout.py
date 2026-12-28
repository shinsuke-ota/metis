"""Pages of the summary screen as people arranged them, stored in the node database.

``cards: None`` means automatic: one card for each kind of device present, then the nodes. A card
names a ``source`` (a plugin, or "nodes"), the devices it covers (None: all of that kind, including
ones added later) and the options its plugin offers in devices/<name>/summary.py.
"""
import json
import logging
import re
import sqlite3
from contextlib import closing

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

import operation_log

LOG = logging.getLogger(__name__)
KEY = "summary_layout"
PAGE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CardLayout(Strict):
    source: str = Field(max_length=100)
    devices: list[str] | None = Field(default=None, max_length=1000)
    title: str = Field(default="", max_length=60)
    width: int | None = Field(default=None, ge=1, le=3)
    options: dict[str, StrictInt | StrictStr | list[StrictStr] | None] = Field(default={}, max_length=500)


class PageLayout(Strict):
    id: str
    name: str = Field(max_length=40)
    cards: list[CardLayout] | None = Field(default=None, max_length=60)

    @field_validator("id")
    @classmethod
    def check_id(cls, value):
        if not PAGE_ID.fullmatch(value):
            raise ValueError("ページの URL は半角の英小文字・数字・_・- で40文字以内にしてください")
        return value

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if not value.strip():
            raise ValueError("ページ名を入力してください")
        return value.strip()


class Layout(Strict):
    revision: int = 0
    pages: list[PageLayout] = Field(min_length=1, max_length=50)

    @field_validator("pages")
    @classmethod
    def check_pages(cls, pages):
        if len({page.id for page in pages}) != len(pages):
            raise ValueError("同じ URL のページがあります")
        return pages


class LayoutConflict(Exception):
    pass


DEFAULT = Layout(pages=[PageLayout(id="all", name="全体")])


def load():
    with closing(sqlite3.connect(operation_log.database(), timeout=5)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        row = db.execute("SELECT value FROM config WHERE key = ?", (KEY,)).fetchone()
    try:
        return Layout.model_validate(json.loads(row[0])) if row else DEFAULT
    except ValueError:  # e.g. written by a newer version: the node must still start
        LOG.exception("Ignoring the stored summary layout")
        return DEFAULT


def save(layout, current):
    """Store layout and return it with its new revision; it must be based on current."""
    if layout.revision != current.revision:
        raise LayoutConflict("ほかの人が先に保存しました。読み込み直してから編集してください")
    saved = layout.model_copy(update={"revision": current.revision + 1})
    with closing(sqlite3.connect(operation_log.database(), timeout=5)) as db, db:
        db.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (KEY, saved.model_dump_json()))
    return saved
