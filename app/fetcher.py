"""Download a calendar source URL and return its bytes + content type."""
from __future__ import annotations

import hashlib

import requests

USER_AGENT = (
    "SchoolNoSchoolCalendarBot/1.0 (+subscribable no-school calendar feed)"
)
TIMEOUT = 30


def fetch(url: str) -> tuple[bytes, str]:
    """Fetch a URL, returning (content_bytes, content_type)."""
    resp = requests.get(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "")


def content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
