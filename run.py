#!/usr/bin/env python3
"""Run the web server.

    python run.py            # serve on http://0.0.0.0:8000
    PORT=5000 python run.py
"""
from __future__ import annotations

import os

from app.web import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    # threaded so the .ics feed stays responsive during refreshes.
    app.run(host=host, port=port, threaded=True)
