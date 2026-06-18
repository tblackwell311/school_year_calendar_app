"""Tests for ICS generation and the persistence/refresh diffing logic."""
import datetime as dt
import os
import tempfile
from pathlib import Path

import pytest

# Point the app at a throwaway database BEFORE importing modules that read it.
_tmp = tempfile.mkdtemp()
os.environ["DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["REFRESH_ON_STARTUP"] = "false"

from app import db  # noqa: E402
from app.icsfeed import build_ics  # noqa: E402
from app.models import NoSchoolEvent, SCOPE_DISTRICT, SCOPE_PARTIAL  # noqa: E402


@pytest.fixture
def sample_events():
    return [
        NoSchoolEvent("Winter Break", dt.date(2026, 12, 21),
                      dt.date(2027, 1, 1), SCOPE_DISTRICT, "break"),
        NoSchoolEvent("Teacher Workday", dt.date(2027, 1, 4),
                      dt.date(2027, 1, 4), SCOPE_DISTRICT, "teacher"),
        NoSchoolEvent("No School for Pre-K", dt.date(2026, 12, 18),
                      dt.date(2026, 12, 18), SCOPE_PARTIAL, "no-school"),
    ]


def test_ics_is_valid_and_all_day(sample_events):
    raw = build_ics(
        district_id="abc", calendar_name="Test — No School",
        events=sample_events, include_partial=False, skip_weekends=True,
    )
    text = raw.decode()
    assert "BEGIN:VCALENDAR" in text and "END:VCALENDAR" in text
    assert "X-WR-CALNAME:Test — No School" in text
    # All-day events use VALUE=DATE (no time component).
    assert "DTSTART;VALUE=DATE:20261221" in text
    # Partial Pre-K day excluded by default.
    assert "DTSTART;VALUE=DATE:20261218" not in text
    # Weekend Dec 26/27 inside Winter Break excluded as event starts
    # (Dec 26 may still appear as the exclusive DTEND of Fri Dec 25).
    assert "DTSTART;VALUE=DATE:20261226" not in text
    assert "DTSTART;VALUE=DATE:20261227" not in text


def test_ics_can_be_reparsed(sample_events):
    from icalendar import Calendar
    raw = build_ics(
        district_id="abc", calendar_name="Test", events=sample_events,
        include_partial=True, skip_weekends=True,
    )
    cal = Calendar.from_ical(raw)
    summaries = [c.get("summary") for c in cal.walk("VEVENT")]
    assert any("Pre-K" in str(s) for s in summaries)


def test_db_roundtrip_and_diff(sample_events):
    db.init_db()
    did = db.create_district("Testville", "http://example.com/cal.pdf")

    db.replace_events(did, sample_events)
    loaded = db.get_events(did)
    assert len(loaded) == len(sample_events)
    assert loaded[0].label in {e.label for e in sample_events}

    # Replacing wipes and rewrites (no duplicates).
    db.replace_events(did, sample_events[:1])
    assert len(db.get_events(did)) == 1

    db.add_change(did, "1 added, 0 removed", ["2027-05-07 — No School"], [])
    changes = db.get_changes(did)
    assert changes[0]["summary"] == "1 added, 0 removed"
    assert changes[0]["added"] == ["2027-05-07 — No School"]
