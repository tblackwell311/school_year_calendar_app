"""Refresh pipeline: fetch a district's source, extract days off, diff, store.

This is what the weekly scheduler (and the manual "Refresh now" button) calls.
"""
from __future__ import annotations

import logging

from . import db, fetcher, notifier
from .extract import extract_events
from .extract.pdf_text import source_to_text
from .icsfeed import day_label_map
from .models import NoSchoolEvent

log = logging.getLogger(__name__)


def _day_set(events: list[NoSchoolEvent], include_partial: bool,
             skip_weekends: bool) -> dict:
    days = day_label_map(events, include_partial, skip_weekends)
    return {d.isoformat(): label for d, label in days.items()}


def refresh_district(district_id: str) -> dict:
    """Re-scrape one district and persist the result.

    Returns a summary dict: ``{status, changed, added, removed, count, method}``.
    """
    district = db.get_district(district_id)
    if district is None:
        raise ValueError(f"Unknown district {district_id}")

    include_partial = bool(district["include_partial"])
    skip_weekends = bool(district["skip_weekends"])

    # Snapshot the current day set before refreshing, to diff against.
    before = _day_set(db.get_events(district_id), include_partial, skip_weekends)

    try:
        data, content_type = fetcher.fetch(district["source_url"])
        text = source_to_text(data, content_type, district["source_url"])
        events, method = extract_events(text)
        new_hash = fetcher.content_hash(data)
    except Exception as exc:
        log.exception("Refresh failed for %s", district_id)
        db.update_district_status(district_id, status=f"error: {exc}")
        return {"status": "error", "error": str(exc), "changed": False}

    if not events:
        db.update_district_status(
            district_id, status="no events found", extract_method=method,
            content_hash=new_hash,
        )
        return {"status": "no-events", "changed": False, "count": 0,
                "method": method}

    db.replace_events(district_id, events)
    after = _day_set(events, include_partial, skip_weekends)

    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = bool(added or removed) and bool(before)  # first load isn't a change

    if changed:
        summary = f"{len(added)} added, {len(removed)} removed"
        db.add_change(
            district_id, summary,
            [f"{d} — {after[d]}" for d in added],
            [f"{d} — {before[d]}" for d in removed],
        )
        notifier.notify_change(
            district["name"],
            [f"{d} — {after[d]}" for d in added],
            [f"{d} — {before[d]}" for d in removed],
        )

    db.update_district_status(
        district_id, status="ok", extract_method=method,
        content_hash=new_hash, changed=changed,
    )
    log.info(
        "Refreshed %s: %d events, %d no-school days (%s)%s",
        district["name"], len(events), len(after), method,
        f" CHANGED ({summary})" if changed else "",
    )
    return {
        "status": "ok", "changed": changed, "added": added, "removed": removed,
        "count": len(after), "method": method,
    }


def refresh_all() -> list[dict]:
    results = []
    for district in db.list_districts():
        results.append({"id": district["id"], **refresh_district(district["id"])})
    return results
