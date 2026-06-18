"""Tests for the heuristic extractor against the real SMSD 2026-27 calendar."""
import datetime as dt
from pathlib import Path

import pytest

from app.extract import heuristic
from app.models import SCOPE_DISTRICT, SCOPE_NONE, SCOPE_PARTIAL, dedupe_to_days

FIXTURE = Path(__file__).parent / "fixtures" / "smsd_2026_27.txt"


@pytest.fixture(scope="module")
def text():
    return FIXTURE.read_text()


@pytest.fixture(scope="module")
def events(text):
    return heuristic.extract(text)


def test_infer_school_year(text):
    assert heuristic.infer_school_year(text) == (2026, 2027)


def _labels_for(events, date):
    return {e.label for e in events if e.start <= date <= e.end
            and e.scope != SCOPE_NONE}


def test_known_no_school_days_present(events):
    days = dedupe_to_days(events, weekdays_only=True, include_partial=False)

    # Single holidays / no-school days.
    assert dt.date(2026, 9, 7) in days       # Labor Day
    assert dt.date(2026, 9, 18) in days      # Professional Learning
    assert dt.date(2027, 1, 18) in days      # MLK Day
    assert dt.date(2027, 2, 15) in days      # Presidents' Day
    assert dt.date(2027, 5, 31) in days      # Memorial Day

    # Spring Break (was the tricky one: no "no school" text).
    for d in range(15, 20):
        assert dt.date(2027, 3, d) in days
    assert "Spring Break" in days[dt.date(2027, 3, 16)]


def test_thanksgiving_break_range(events):
    days = dedupe_to_days(events, weekdays_only=True)
    for d in range(23, 28):            # Mon Nov 23 – Fri Nov 27
        assert dt.date(2026, 11, d) in days
    assert dt.date(2026, 11, 28) not in days  # Saturday excluded


def test_winter_break_crosses_year(events):
    days = dedupe_to_days(events, weekdays_only=True)
    assert dt.date(2026, 12, 21) in days
    assert dt.date(2027, 1, 1) in days        # within Dec 21 – Jan 4
    assert dt.date(2027, 1, 4) in days


def test_in_session_days_excluded(events):
    days = dedupe_to_days(events, weekdays_only=True)
    # First day of school / classes begin must NOT be a day off.
    assert dt.date(2026, 8, 12) not in days
    assert dt.date(2026, 8, 13) not in days
    # Semester exam days are in session.
    assert dt.date(2026, 12, 16) not in days
    # Summer office-only closures are not school days off.
    assert dt.date(2026, 7, 3) not in days    # Independence Day (offices)
    assert dt.date(2027, 6, 18) not in days   # Juneteenth (offices)


def test_prek_only_is_partial(events):
    # "NO School for Pre-K" Dec 18 should be partial, excluded by default…
    default = dedupe_to_days(events, include_partial=False)
    assert dt.date(2026, 12, 18) not in default
    # …but present when partial days are included.
    withp = dedupe_to_days(events, include_partial=True)
    assert dt.date(2026, 12, 18) in withp


def test_total_district_day_count(events):
    days = dedupe_to_days(events, weekdays_only=True, include_partial=False)
    # 30 single/holiday weekdays + 5 Spring Break weekdays = 35.
    assert len(days) == 35


def test_offices_closed_classified_none(text):
    evs = heuristic.extract(text)
    july3 = [e for e in evs if e.start == dt.date(2026, 7, 3)]
    assert july3 and all(e.scope == SCOPE_NONE for e in july3)
