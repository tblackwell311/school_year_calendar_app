"""Optional Claude-powered extractor for arbitrary calendar formats.

Used only when ANTHROPIC_API_KEY is configured. Claude reads the messy calendar
text and returns structured no-school events, which is far more robust than
regex for districts that don't use the dotted-leader legend format.
"""
from __future__ import annotations

import datetime as dt
import json

from .. import config
from ..models import NoSchoolEvent, SCOPE_DISTRICT, SCOPE_NONE, SCOPE_PARTIAL

_SYSTEM = """You are a precise data extractor for U.S. school district calendars.
You are given the raw text of a published school-year calendar. Identify every
calendar entry and determine whether, on those dates, school is NOT in session
for students.

Return ONLY a JSON object (no prose) of the form:
{"school_year_start": 2026, "events": [
  {"label": "Thanksgiving Break", "start": "2026-11-23", "end": "2026-11-27",
   "scope": "district", "category": "break"}
]}

Rules:
- "start"/"end" are inclusive ISO dates (YYYY-MM-DD). Single days: start == end.
- scope = "district" when ALL students (Pre-K through 12) are off.
- scope = "partial" when only some grades are off (e.g. "No School for Pre-K").
- scope = "in-session" when school IS in session that day (regular days, exam
  days, early-dismissal days, evening conference events, teacher-only workdays
  that fall in summer, or days when only offices are closed). Include these too
  so nothing is lost, but mark them in-session.
- category is one of: break, holiday, teacher, conferences, no-school.
- Infer the correct calendar year for each month from the school year
  (July-December use the start year; January-June use the next year).
- Days where "Offices Closed" but school was already out (summer) are
  "in-session" (not a school day off)."""


def extract(text: str) -> list[NoSchoolEvent]:
    """Call Claude to extract events. Raises on misconfiguration/SDK errors."""
    from anthropic import Anthropic

    client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
    # Keep prompt size bounded for very large pages.
    payload = text[:60000]
    msg = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=4096,
        system=_SYSTEM,
        messages=[{
            "role": "user",
            "content": f"Calendar text:\n\n{payload}\n\nReturn the JSON now.",
        }],
    )
    raw = "".join(
        block.text for block in msg.content if getattr(block, "type", "") == "text"
    ).strip()
    data = _loads(raw)

    valid_scopes = {SCOPE_DISTRICT, SCOPE_PARTIAL, SCOPE_NONE}
    events: list[NoSchoolEvent] = []
    for item in data.get("events", []):
        try:
            start = dt.date.fromisoformat(item["start"])
            end = dt.date.fromisoformat(item.get("end", item["start"]))
        except (KeyError, ValueError):
            continue
        if end < start:
            start, end = end, start
        scope = item.get("scope", SCOPE_DISTRICT)
        if scope not in valid_scopes:
            scope = SCOPE_DISTRICT
        events.append(
            NoSchoolEvent(
                label=str(item.get("label", "No School")).strip() or "No School",
                start=start,
                end=end,
                scope=scope,
                category=str(item.get("category", "no-school")),
            )
        )
    return events


def _loads(raw: str) -> dict:
    """Parse JSON that may be wrapped in markdown fences or extra text."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```", 2)[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return json.loads(raw)
