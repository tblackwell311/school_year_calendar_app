"""Lightweight data structures shared across the app."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Iterator

# Scope of a calendar entry.
SCOPE_DISTRICT = "district"   # everyone (Pre-K through 12) is off
SCOPE_PARTIAL = "partial"     # only some grades are off (e.g. Pre-K only)
SCOPE_NONE = "in-session"     # school is in session (event excluded from feed)


@dataclass
class NoSchoolEvent:
    """A single calendar entry that means school is not in session.

    ``start`` and ``end`` are inclusive calendar dates. A single day has
    ``start == end``.
    """

    label: str
    start: dt.date
    end: dt.date
    scope: str = SCOPE_DISTRICT
    category: str = "no-school"  # break | holiday | teacher | conferences | no-school

    def iter_dates(self, weekdays_only: bool = True) -> Iterator[dt.date]:
        cur = self.start
        one = dt.timedelta(days=1)
        while cur <= self.end:
            if not weekdays_only or cur.weekday() < 5:
                yield cur
            cur += one

    def span_days(self) -> int:
        return (self.end - self.start).days + 1

    def date_range_str(self) -> str:
        if self.start == self.end:
            return self.start.strftime("%a, %b %-d, %Y")
        return (
            f"{self.start.strftime('%a, %b %-d')} – "
            f"{self.end.strftime('%a, %b %-d, %Y')}"
        )


def dedupe_to_days(
    events: list[NoSchoolEvent],
    weekdays_only: bool = True,
    include_partial: bool = False,
) -> dict[dt.date, str]:
    """Collapse possibly-overlapping events into one label per calendar day.

    When several events cover the same day, the one spanning the most days
    wins (so a "Winter Break" range beats a single "Teacher Workday" that
    falls inside it), which produces cleaner phone-calendar entries.
    """
    chosen: dict[dt.date, NoSchoolEvent] = {}
    for ev in events:
        if ev.scope == SCOPE_NONE:
            continue
        if ev.scope == SCOPE_PARTIAL and not include_partial:
            continue
        for day in ev.iter_dates(weekdays_only=weekdays_only):
            incumbent = chosen.get(day)
            if incumbent is None or ev.span_days() > incumbent.span_days():
                chosen[day] = ev
    return {day: ev.label for day, ev in sorted(chosen.items())}
