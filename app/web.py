"""Flask web app: dashboard, district management, and the .ics feed."""
from __future__ import annotations

import logging
import threading

from flask import (
    Flask, Response, abort, redirect, render_template, request, url_for,
)

from . import config, db, refresh, scheduler
from .icsfeed import build_ics, day_label_map
from .models import SCOPE_NONE


def create_app() -> Flask:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    app = Flask(__name__)
    db.init_db()

    if config.REFRESH_ON_STARTUP:
        threading.Thread(target=_safe_refresh_all, daemon=True).start()
    scheduler.start()

    # --- dashboard ---------------------------------------------------------
    @app.route("/")
    def index():
        districts = db.list_districts()
        return render_template(
            "index.html", districts=districts, base_url=_base_url()
        )

    @app.route("/districts/add", methods=["GET", "POST"])
    def add_district():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            url = request.form.get("source_url", "").strip()
            tz = request.form.get("timezone", config.DEFAULT_TZ).strip()
            include_partial = bool(request.form.get("include_partial"))
            skip_weekends = bool(request.form.get("skip_weekends"))
            if not name or not url:
                return render_template(
                    "add.html", error="Name and calendar URL are required.",
                    form=request.form, default_tz=config.DEFAULT_TZ,
                )
            did = db.create_district(
                name, url, tz, include_partial, skip_weekends
            )
            threading.Thread(
                target=_safe_refresh, args=(did,), daemon=True
            ).start()
            return redirect(url_for("district_detail", district_id=did))
        return render_template(
            "add.html", default_tz=config.DEFAULT_TZ, form={}
        )

    @app.route("/districts/<district_id>")
    def district_detail(district_id):
        district = db.get_district(district_id)
        if district is None:
            abort(404)
        events = db.get_events(district_id)
        include_partial = bool(district["include_partial"])
        skip_weekends = bool(district["skip_weekends"])
        days = day_label_map(events, include_partial, skip_weekends)
        in_session = [e for e in events if e.scope == SCOPE_NONE]
        return render_template(
            "district.html",
            district=district,
            days=days,
            day_count=len(days),
            in_session=in_session,
            changes=db.get_changes(district_id),
            feed_url=_feed_url(district_id),
            webcal_url=_feed_url(district_id, webcal=True),
        )

    @app.route("/districts/<district_id>/refresh", methods=["POST"])
    def refresh_now(district_id):
        if db.get_district(district_id) is None:
            abort(404)
        refresh.refresh_district(district_id)
        return redirect(url_for("district_detail", district_id=district_id))

    @app.route("/districts/<district_id>/delete", methods=["POST"])
    def delete(district_id):
        db.delete_district(district_id)
        return redirect(url_for("index"))

    # --- the subscribable feed --------------------------------------------
    @app.route("/calendar/<district_id>.ics")
    def calendar_feed(district_id):
        district = db.get_district(district_id)
        if district is None:
            abort(404)
        events = db.get_events(district_id)
        ics = build_ics(
            district_id=district_id,
            calendar_name=f"{district['name']} — No School Days",
            events=events,
            include_partial=bool(district["include_partial"]),
            skip_weekends=bool(district["skip_weekends"]),
            refresh_hours=config.CHECK_INTERVAL_HOURS,
        )
        return Response(
            ics,
            mimetype="text/calendar",
            headers={
                "Content-Disposition": (
                    f'inline; filename="{district_id}.ics"'
                ),
                "Cache-Control": "max-age=3600, public",
            },
        )

    @app.route("/healthz")
    def healthz():
        return {"status": "ok", "districts": len(db.list_districts())}

    return app


# --- helpers ---------------------------------------------------------------

def _base_url() -> str:
    if config.PUBLIC_BASE_URL:
        return config.PUBLIC_BASE_URL
    return request.url_root.rstrip("/")


def _feed_url(district_id: str, webcal: bool = False) -> str:
    base = _base_url()
    path = f"/calendar/{district_id}.ics"
    if webcal:
        # webcal:// makes iOS/Android offer to *subscribe* (auto-updating)
        # rather than import a one-time copy.
        stripped = base.split("://", 1)[-1]
        return f"webcal://{stripped}{path}"
    return f"{base}{path}"


def _safe_refresh(district_id: str) -> None:
    try:
        refresh.refresh_district(district_id)
    except Exception:
        logging.getLogger(__name__).exception("Initial refresh failed")


def _safe_refresh_all() -> None:
    try:
        refresh.refresh_all()
    except Exception:
        logging.getLogger(__name__).exception("Startup refresh failed")
