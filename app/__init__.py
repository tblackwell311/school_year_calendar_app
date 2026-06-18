"""School-year no-school calendar app.

Scrapes a school district's published calendar, extracts the days school is
NOT in session, and serves them as a subscribable iCalendar (.ics) feed that
phones can subscribe to. A weekly job re-checks the source and updates the feed
automatically when the district changes the days off.
"""

__version__ = "1.0.0"
