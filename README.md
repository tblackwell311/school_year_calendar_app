# 📅 School-Year No-School Calendar

Reads a school district's published calendar, figures out the **days school is
*not* in session** (holidays, breaks, teacher workdays, professional-learning
days, parent-conference days, etc.), and publishes them as a **subscribable
calendar feed** you add to your iPhone or Android phone.

Because phones *subscribe* to the feed (rather than importing a one-time copy),
the app re-checks the district website **once a week** and any change to the
days off flows automatically to every subscribed phone. Changes are also logged
in the dashboard and can optionally email you.

It was built and validated against the Shawnee Mission School District 2026-27
PDF calendar (35 no-school weekdays extracted), and generalizes to other
districts.

---

## How it works

```
 District calendar URL (PDF or web page)
        │  fetch (weekly)
        ▼
   extract text  ──►  no-school extractor  ──►  SQLite store
   (pdfplumber/        (heuristic rules, with        │
    BeautifulSoup)      optional Claude fallback)     │  diff vs. last run → change log + email
        │                                             ▼
        └────────────────────────────────►  /calendar/<id>.ics  ◄── iPhone / Android subscribe
```

- **Extractor.** The default is a no-dependency heuristic parser that reads the
  common "dotted-leader legend" calendar layout
  (`No School Pre-K-12, Thanksgiving Break . . . . November 23-27`) and decides
  whether each entry means the *whole district* is off, only *some grades*
  (e.g. "No School for Pre-K"), or that school is *in session* (exam days,
  early-dismissal days, evening conference events, summer office closures).
  If you set `ANTHROPIC_API_KEY`, the app can fall back to **Claude** to read
  districts whose calendars don't fit that layout (see below).
- **Feed.** Each no-school day becomes an all-day event in a standard `.ics`
  feed with `REFRESH-INTERVAL`/`X-PUBLISHED-TTL` hints so phones re-poll weekly.
- **Monitoring.** An APScheduler job re-scrapes every district on an interval
  (default **168 hours = weekly**) and records what days were added/removed.

---

## Quick start (local)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the web app
python run.py            # → http://localhost:8000
```

Open <http://localhost:8000>, click **+ Add district**, and paste your
district's calendar URL (a PDF or a web page). The app scans it and shows the
no-school days plus a **Subscribe** link.

### Or use the command line

```bash
python manage.py add "Shawnee Mission School District" \
  "https://resources.finalsite.net/images/v1781018436/smsdorg/azylkxei1bnpuduxogzg/Calendar26-27-8.pdf"

python manage.py list            # show districts + ids
python manage.py show <id>       # print the detected no-school days
python manage.py ics  <id>       # print the .ics feed
python manage.py refresh         # re-check every district now
```

---

## Subscribing on your phone

The feed must be reachable from the internet for your phone to subscribe (see
**Deploying**). Once it is:

- **iPhone / iPad:** open the `webcal://…` link shown on the district page in
  Safari and tap **Subscribe**. (Or *Settings → Calendar → Accounts → Add
  Account → Other → Add Subscribed Calendar* and paste the `https://…/.ics` URL.)
- **Android (Google Calendar):** on a computer, go to Google Calendar →
  **Other calendars → From URL**, paste the `https://…/.ics` URL. It syncs to
  the Google Calendar app on your phone.

Both refresh on their own schedule, so when the district changes a day off the
update appears automatically — no re-importing.

A one-time `.ics` **download** is also offered for anyone who'd rather import a
static copy (it won't auto-update).

---

## Deploying (so phones can subscribe)

Any host that can run a Python web process works. Set `PUBLIC_BASE_URL` so the
subscription links point at your public hostname.

**Docker:**

```bash
docker build -t no-school-calendar .
docker run -d -p 8000:8000 -v $PWD/data:/data \
  -e PUBLIC_BASE_URL=https://calendar.example.com \
  no-school-calendar
```

Then put it behind HTTPS (a reverse proxy, or a platform like Fly.io / Render /
Railway). Point a domain at it and you're done. The SQLite database and any
state live in the mounted `/data` volume.

---

## Configuration

All optional — see `.env.example`. Copy it to `.env` to override.

| Variable | Default | Purpose |
|---|---|---|
| `PUBLIC_BASE_URL` | request host | Public URL used to build subscription links |
| `CHECK_INTERVAL_HOURS` | `168` (weekly) | How often to re-check each district |
| `DEFAULT_TZ` | `America/Chicago` | Default timezone for new districts |
| `ANTHROPIC_API_KEY` | — | Enables the Claude extractor for non-standard calendars |
| `CLAUDE_MODEL` | `claude-opus-4-8` | Model used by the Claude extractor |
| `EXTRACTOR_MODE` | `auto` | `auto` (heuristic, Claude fallback) · `claude` · `heuristic` |
| `SMTP_*`, `NOTIFY_EMAIL` | — | Email you when a district's days off change |

### Optional: Claude-powered extraction

The heuristic parser handles the widely-used legend-style layout with no API
key. For districts whose calendars are formatted differently, set
`ANTHROPIC_API_KEY`; in `auto` mode the app uses Claude only when the heuristic
finds nothing, returning the same structured no-school events.

---

## Running the tests

```bash
pip install pytest
pytest
```

The suite validates extraction against the real SMSD 2026-27 calendar text
(`tests/fixtures/`), the all-day `.ics` generation, and the database/diff logic.

---

## Notes & limitations

- Auto-updating subscriptions require the feed to be **publicly hosted**; on a
  laptop only that machine can reach it.
- Phone calendar apps choose their own refresh cadence for subscribed feeds
  (often several hours to a day); the *server* re-checks the district weekly.
- The heuristic targets the common dotted-leader legend layout. For other
  layouts, enable the Claude extractor or extend `app/extract/heuristic.py`.
- Always confirm the dates against the district's official calendar — this is a
  convenience tool, not the system of record.
```
