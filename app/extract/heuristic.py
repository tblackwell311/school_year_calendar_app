"""Rule-based extractor for school calendars that use a dotted-leader legend.

Many district calendars (and the common Finalsite PDF template) list events as::

    No School Pre-K-12, Thanksgiving Break . . . . . . . November 23-27

i.e. a description, a run of dot leaders, then a date or date range. This parser
reads those lines, parses the dates, and classifies whether the entry means
school is not in session for the whole district.

It needs no API key and is the default extractor.
"""
from __future__ import annotations

import datetime as dt
import re

from ..models import (
    NoSchoolEvent,
    SCOPE_DISTRICT,
    SCOPE_NONE,
    SCOPE_PARTIAL,
)

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12, "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7,
    "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

_MONTH_RE = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t)?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)"
)

# A line that belongs to the legend: a run of ". . ." dot leaders.
_LEADER_RE = re.compile(r"(\.\s){3,}\.")
_SPLIT_RE = re.compile(r"\s*(?:\.\s){2,}\.*\s*")

# Date expression at the start of the text following the dot leaders.
_DATE_RE = re.compile(
    r"^(?P<m1>" + _MONTH_RE + r")\.?\s+"
    r"(?P<d1>\d{1,2})"
    r"(?P<more>(?:\s*,\s*\d{1,2})+|"
    r"\s*[-–—]\s*(?:(?P<m2>" + _MONTH_RE + r")\.?\s+)?(?P<d2>\d{1,2})"
    r")?",
    re.IGNORECASE,
)

# Leading tokens that are mini-calendar noise rather than the description.
_NOISE_TOKEN = re.compile(
    r"^(?:" + _MONTH_RE + r"|20\d\d|[SMTWF]|\d{1,2})$", re.IGNORECASE
)

# Holiday names that imply the whole district is closed when they appear with
# no other qualifier.
_CLOSED_HOLIDAYS = (
    "memorial day", "labor day", "thanksgiving", "new year",
    "martin luther king", "presidents", "president’s",
    "presidents’", "christmas",
)


def infer_school_year(text: str) -> tuple[int, int]:
    """Find the school year, e.g. '2026-2027', returning (start, end) years."""
    m = re.search(r"(20\d\d)\s*[-–—]\s*(20\d\d)", text)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"(20\d\d)\s*[-–—]\s*(\d\d)\b", text)
    if m:
        start = int(m.group(1))
        return start, start - start % 100 + int(m.group(2))
    # Fall back to the current academic year.
    today = dt.date.today()
    start = today.year if today.month >= 7 else today.year - 1
    return start, start + 1


def _classify(desc: str) -> str:
    """Decide whether a legend entry means no school, and for whom."""
    d = desc.lower()
    # "Offices Closed" with no mention of schools = a summer office holiday.
    if "offices closed" in d and "school" not in d:
        return SCOPE_NONE
    if "no school" in d:
        full_span = re.search(r"pre-?k\s*[-–—]\s*12|grades?\s+pre", d)
        prek_only = "pre-k" in d and not full_span and "12" not in d
        return SCOPE_PARTIAL if prek_only else SCOPE_DISTRICT
    if "schools/offices closed" in d or "schools closed" in d:
        return SCOPE_DISTRICT
    if "break" in d:  # spring break, fall break, ...
        return SCOPE_DISTRICT
    if any(h in d for h in _CLOSED_HOLIDAYS):
        return SCOPE_DISTRICT
    return SCOPE_NONE


def _category(desc: str) -> str:
    d = desc.lower()
    if "break" in d:
        return "break"
    if "conference" in d:
        return "conferences"
    if any(h in d for h in _CLOSED_HOLIDAYS) or "closed" in d:
        return "holiday"
    if "teacher" in d or "professional learning" in d or "workday" in d:
        return "teacher"
    return "no-school"


def _date_for(month: int, day: int, start_year: int, end_year: int) -> dt.date:
    year = start_year if month >= 7 else end_year
    return dt.date(year, month, day)


def _parse_dates(
    post: str, start_year: int, end_year: int
) -> list[tuple[dt.date, dt.date]]:
    """Parse the date expression at the start of ``post``.

    Returns a list of (start, end) inclusive ranges. Comma-lists become several
    single-day ranges; ``A-B`` becomes one range.
    """
    m = _DATE_RE.match(post.strip())
    if not m:
        return []
    m1 = MONTHS[m.group("m1").lower().rstrip(".")]
    d1 = int(m.group("d1"))
    more = m.group("more") or ""

    if "," in more:
        days = [d1] + [int(x) for x in re.findall(r"\d{1,2}", more)]
        out = []
        for day in days:
            try:
                d = _date_for(m1, day, start_year, end_year)
                out.append((d, d))
            except ValueError:
                pass
        return out

    if m.group("d2"):
        d2 = int(m.group("d2"))
        m2 = MONTHS[m.group("m2").lower().rstrip(".")] if m.group("m2") else m1
        try:
            start = _date_for(m1, d1, start_year, end_year)
            end = _date_for(m2, d2, start_year, end_year)
        except ValueError:
            return []
        if end < start:
            start, end = end, start
        return [(start, end)]

    try:
        d = _date_for(m1, d1, start_year, end_year)
    except ValueError:
        return []
    return [(d, d)]


def _description(pre: str) -> str:
    toks = pre.split()
    while toks and _NOISE_TOKEN.match(toks[0]):
        toks.pop(0)
    return " ".join(toks).strip()


def extract(text: str, start_year: int | None = None,
            end_year: int | None = None) -> list[NoSchoolEvent]:
    """Extract no-school events from dotted-leader legend text."""
    if start_year is None or end_year is None:
        sy, ey = infer_school_year(text)
        start_year = start_year or sy
        end_year = end_year or ey

    events: list[NoSchoolEvent] = []
    for line in text.splitlines():
        if not _LEADER_RE.search(line):
            continue
        parts = _SPLIT_RE.split(line, maxsplit=1)
        if len(parts) != 2:
            continue
        pre, post = parts
        desc = _description(pre)
        if not desc:
            continue
        ranges = _parse_dates(post, start_year, end_year)
        if not ranges:
            continue
        scope = _classify(desc)
        category = _category(desc)
        for start, end in ranges:
            events.append(
                NoSchoolEvent(
                    label=desc,
                    start=start,
                    end=end,
                    scope=scope,
                    category=category,
                )
            )
    return events
