"""Build a subscribable iCalendar (.ics) feed of no-school days."""
from __future__ import annotations

import datetime as dt
import hashlib

from icalendar import Calendar, Event

from .models import NoSchoolEvent, dedupe_to_days

PRODID = "-//school_year_calendar_app//No-School Calendar//EN"


def _uid(district_id: str, day: dt.date, label: str) -> str:
    h = hashlib.md5(f"{day.isoformat()}|{label}".encode()).hexdigest()[:10]
    return f"{district_id}-{day.isoformat()}-{h}@no-school"


def build_ics(
    *,
    district_id: str,
    calendar_name: str,
    events: list[NoSchoolEvent],
    include_partial: bool = False,
    skip_weekends: bool = True,
    refresh_hours: int = 168,
) -> bytes:
    """Render no-school events as an all-day-event .ics calendar.

    Each distinct day becomes one all-day VEVENT. Subscription clients
    (iOS/Android) re-poll the URL, so updating the underlying events updates
    every subscriber automatically.
    """
    cal = Calendar()
    cal.add("prodid", PRODID)
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("method", "PUBLISH")
    cal.add("x-wr-calname", calendar_name)
    cal.add("name", calendar_name)
    cal.add("x-wr-caldesc", "Days school is not in session")
    # Hint clients how often to refresh a subscribed feed.
    cal.add("x-published-ttl", f"PT{refresh_hours}H")
    cal.add("refresh-interval;value=duration", f"PT{refresh_hours}H")

    days = dedupe_to_days(
        events, weekdays_only=skip_weekends, include_partial=include_partial
    )
    stamp = dt.datetime.now(dt.timezone.utc)

    for day, label in days.items():
        ev = Event()
        ev.add("uid", _uid(district_id, day, label))
        ev.add("summary", f"No School — {label}")
        ev.add("dtstart", day)                       # VALUE=DATE -> all-day
        ev.add("dtend", day + dt.timedelta(days=1))  # exclusive end
        ev.add("dtstamp", stamp)
        ev.add("transp", "TRANSPARENT")
        ev.add("description", label)
        cal.add_component(ev)

    return cal.to_ical()


def day_label_map(
    events: list[NoSchoolEvent],
    include_partial: bool = False,
    skip_weekends: bool = True,
) -> dict[dt.date, str]:
    """Public helper for the web UI to list the same days the feed contains."""
    return dedupe_to_days(
        events, weekdays_only=skip_weekends, include_partial=include_partial
    )
