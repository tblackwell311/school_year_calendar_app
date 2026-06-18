"""Application configuration, read from environment variables.

All settings have sensible defaults so the app runs with zero configuration.
Copy ``.env.example`` to ``.env`` to override.
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # optional convenience: load a local .env if present
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite database location.
DB_PATH = Path(os.environ.get("DB_PATH", DATA_DIR / "calendar.db"))

# Public base URL of this server, used to render subscription links
# (e.g. https://calendar.example.com). No trailing slash.
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")

# How often the background scheduler re-checks every district, in hours.
# Default: weekly (168 hours), as requested.
CHECK_INTERVAL_HOURS = int(os.environ.get("CHECK_INTERVAL_HOURS", "168"))

# Run an initial refresh of all districts on startup.
REFRESH_ON_STARTUP = os.environ.get("REFRESH_ON_STARTUP", "true").lower() == "true"

# Default IANA timezone used for all-day event semantics / display.
DEFAULT_TZ = os.environ.get("DEFAULT_TZ", "America/Chicago")

# Whether the weekly scheduler runs inside the web process.
ENABLE_SCHEDULER = os.environ.get("ENABLE_SCHEDULER", "true").lower() == "true"

# --- Optional Claude-powered extractor -------------------------------------
# When ANTHROPIC_API_KEY is set, the app can use Claude to extract no-school
# days from arbitrary / messy calendar formats the heuristic parser can't read.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-4-8")
# "auto"  -> use heuristic, fall back to Claude only if heuristic finds nothing
# "claude"-> always prefer Claude when a key is available
# "heuristic" -> never use Claude
EXTRACTOR_MODE = os.environ.get("EXTRACTOR_MODE", "auto").lower()

# --- Optional email-on-change notifications --------------------------------
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER)
NOTIFY_EMAIL = os.environ.get("NOTIFY_EMAIL", "")


def claude_enabled() -> bool:
    return bool(ANTHROPIC_API_KEY) and EXTRACTOR_MODE != "heuristic"
