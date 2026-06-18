#!/usr/bin/env python3
"""Command-line management for the no-school calendar app.

Examples:
    python manage.py add "Shawnee Mission SD" https://…/Calendar26-27.pdf
    python manage.py list
    python manage.py refresh           # refresh all districts
    python manage.py refresh <id>      # refresh one district
    python manage.py show <id>         # print the no-school days
    python manage.py ics <id>          # print the .ics feed
    python manage.py delete <id>
"""
from __future__ import annotations

import sys

from app import db
from app.icsfeed import build_ics, day_label_map
from app.refresh import refresh_all, refresh_district


def _usage_and_exit():
    print(__doc__)
    sys.exit(1)


def main(argv: list[str]) -> None:
    db.init_db()
    if not argv:
        _usage_and_exit()
    cmd, rest = argv[0], argv[1:]

    if cmd == "add":
        if len(rest) < 2:
            _usage_and_exit()
        name, url = rest[0], rest[1]
        did = db.create_district(name, url)
        print(f"Added '{name}' (id={did}). Scanning…")
        result = refresh_district(did)
        print(result)

    elif cmd == "list":
        for d in db.list_districts():
            print(f"{d['id']}  {d['name']:35s}  {d['status'] or 'new':12s}  "
                  f"{d['source_url']}")

    elif cmd == "refresh":
        if rest:
            print(refresh_district(rest[0]))
        else:
            for r in refresh_all():
                print(r)

    elif cmd == "show":
        if not rest:
            _usage_and_exit()
        d = db.get_district(rest[0])
        if not d:
            print("No such district"); sys.exit(1)
        days = day_label_map(
            db.get_events(rest[0]),
            include_partial=bool(d["include_partial"]),
            skip_weekends=bool(d["skip_weekends"]),
        )
        print(f"{d['name']}: {len(days)} no-school days")
        for day, label in days.items():
            print(f"  {day}  {day.strftime('%a')}  {label}")

    elif cmd == "ics":
        if not rest:
            _usage_and_exit()
        d = db.get_district(rest[0])
        if not d:
            print("No such district"); sys.exit(1)
        ics = build_ics(
            district_id=d["id"],
            calendar_name=f"{d['name']} — No School Days",
            events=db.get_events(d["id"]),
            include_partial=bool(d["include_partial"]),
            skip_weekends=bool(d["skip_weekends"]),
        )
        sys.stdout.write(ics.decode())

    elif cmd == "delete":
        if not rest:
            _usage_and_exit()
        db.delete_district(rest[0])
        print("Deleted.")

    else:
        _usage_and_exit()


if __name__ == "__main__":
    main(sys.argv[1:])
