"""Background janitor that periodically purges expired temp files.

Started once from `main.py`. Keeps the temp directory bounded even if a
visitor never clicks "download" or closes the tab mid-workflow.
"""
from __future__ import annotations

import threading
import time

from app import config
from app.core.session_store import store


def _run(stop_event: threading.Event) -> None:
    while not stop_event.wait(config.CLEANUP_INTERVAL_SECONDS):
        store.sweep_expired()
        store.sweep_orphans()


def start_cleanup_thread() -> threading.Event:
    stop_event = threading.Event()
    thread = threading.Thread(target=_run, args=(stop_event,), daemon=True)
    thread.start()
    return stop_event
