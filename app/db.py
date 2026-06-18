"""SQLite persistence for districts, extracted events, and change history."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import uuid
from contextlib import contextmanager
from typing import Iterator

from . import config
from .models import NoSchoolEvent

SCHEMA = """
CREATE TABLE IF NOT EXISTS districts (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    timezone        TEXT NOT NULL DEFAULT 'America/Chicago',
    include_partial INTEGER NOT NULL DEFAULT 0,
    skip_weekends   INTEGER NOT NULL DEFAULT 1,
    status          TEXT,
    extract_method  TEXT,
    content_hash    TEXT,
    last_checked    TEXT,
    last_changed    TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    district_id  TEXT NOT NULL REFERENCES districts(id) ON DELETE CASCADE,
    label        TEXT NOT NULL,
    start_date   TEXT NOT NULL,
    end_date     TEXT NOT NULL,
    scope        TEXT NOT NULL,
    category     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_district ON events(district_id);

CREATE TABLE IF NOT EXISTS change_log (
    id           TEXT PRIMARY KEY,
    district_id  TEXT NOT NULL REFERENCES districts(id) ON DELETE CASCADE,
    ts           TEXT NOT NULL,
    summary      TEXT NOT NULL,
    added        TEXT NOT NULL,
    removed      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_changelog_district ON change_log(district_id);
"""


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


# --- districts -------------------------------------------------------------

def create_district(
    name: str,
    source_url: str,
    timezone: str = "America/Chicago",
    include_partial: bool = False,
    skip_weekends: bool = True,
) -> str:
    did = uuid.uuid4().hex[:12]
    with connect() as conn:
        conn.execute(
            """INSERT INTO districts
               (id, name, source_url, timezone, include_partial, skip_weekends,
                status, created_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (did, name, source_url, timezone, int(include_partial),
             int(skip_weekends), "new", _now()),
        )
    return did


def list_districts() -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM districts ORDER BY name"
        ).fetchall()


def get_district(district_id: str) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM districts WHERE id = ?", (district_id,)
        ).fetchone()


def delete_district(district_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM districts WHERE id = ?", (district_id,))


def update_district_status(
    district_id: str,
    status: str,
    *,
    extract_method: str | None = None,
    content_hash: str | None = None,
    changed: bool = False,
) -> None:
    now = _now()
    fields = ["status = ?", "last_checked = ?"]
    values: list = [status, now]
    if extract_method is not None:
        fields.append("extract_method = ?")
        values.append(extract_method)
    if content_hash is not None:
        fields.append("content_hash = ?")
        values.append(content_hash)
    if changed:
        fields.append("last_changed = ?")
        values.append(now)
    values.append(district_id)
    with connect() as conn:
        conn.execute(
            f"UPDATE districts SET {', '.join(fields)} WHERE id = ?", values
        )


# --- events ----------------------------------------------------------------

def replace_events(district_id: str, events: list[NoSchoolEvent]) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM events WHERE district_id = ?", (district_id,))
        conn.executemany(
            """INSERT INTO events
               (district_id, label, start_date, end_date, scope, category)
               VALUES (?,?,?,?,?,?)""",
            [
                (district_id, e.label, e.start.isoformat(), e.end.isoformat(),
                 e.scope, e.category)
                for e in events
            ],
        )


def get_events(district_id: str) -> list[NoSchoolEvent]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE district_id = ? ORDER BY start_date",
            (district_id,),
        ).fetchall()
    return [
        NoSchoolEvent(
            label=r["label"],
            start=dt.date.fromisoformat(r["start_date"]),
            end=dt.date.fromisoformat(r["end_date"]),
            scope=r["scope"],
            category=r["category"],
        )
        for r in rows
    ]


# --- change log ------------------------------------------------------------

def add_change(
    district_id: str, summary: str, added: list[str], removed: list[str]
) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO change_log (id, district_id, ts, summary, added, removed)
               VALUES (?,?,?,?,?,?)""",
            (uuid.uuid4().hex[:12], district_id, _now(), summary,
             json.dumps(added), json.dumps(removed)),
        )


def get_changes(district_id: str, limit: int = 20) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM change_log WHERE district_id = ? "
            "ORDER BY ts DESC LIMIT ?",
            (district_id, limit),
        ).fetchall()
    out = []
    for r in rows:
        out.append({
            "ts": r["ts"],
            "summary": r["summary"],
            "added": json.loads(r["added"]),
            "removed": json.loads(r["removed"]),
        })
    return out
