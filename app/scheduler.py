"""Background scheduler that re-checks every district weekly."""
from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from . import config, refresh

log = logging.getLogger(__name__)
_scheduler: BackgroundScheduler | None = None


def _job() -> None:
    log.info("Weekly check: refreshing all districts")
    try:
        refresh.refresh_all()
    except Exception:  # pragma: no cover
        log.exception("Scheduled refresh failed")


def start() -> BackgroundScheduler | None:
    """Start the weekly job. Idempotent within a process."""
    global _scheduler
    if not config.ENABLE_SCHEDULER or _scheduler is not None:
        return _scheduler

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _job,
        trigger="interval",
        hours=config.CHECK_INTERVAL_HOURS,
        id="weekly_refresh",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    _scheduler.start()
    log.info(
        "Scheduler started: checking every %d hours", config.CHECK_INTERVAL_HOURS
    )
    return _scheduler
