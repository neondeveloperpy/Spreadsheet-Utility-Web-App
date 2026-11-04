"""
Application settings.

Everything here can be overridden with an environment variable of the
same name (e.g. `TABULAFLOW_MAX_UPLOAD_SIZE=52428800`). This keeps the
defaults sane for local development while allowing production
deployments to tighten limits without touching code.
"""
from __future__ import annotations

import os
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(f"TABULAFLOW_{name}", default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    val = os.environ.get(f"TABULAFLOW_{name}")
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


BASE_DIR = Path(__file__).resolve().parent.parent

# All ephemeral, user-uploaded / generated data lives under this directory.
# Nothing outside of it is ever read from or written to based on user input.
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = DATA_DIR / "temp"

APP_NAME = "TabulaFlow"
APP_TAGLINE = "Clean, transform, and understand spreadsheets in your browser."
APP_VERSION = "2.0.0"

DEBUG = _env_bool("DEBUG", False)

# --- Upload safety -----------------------------------------------------
MAX_UPLOAD_SIZE = _env_int("MAX_UPLOAD_SIZE", 25 * 1024 * 1024)  # 25 MB
MAX_ROWS = _env_int("MAX_ROWS", 250_000)
MAX_COLUMNS = _env_int("MAX_COLUMNS", 500)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".tsv", ".json"}

# How long an uploaded/generated dataset is kept on disk before the
# background janitor deletes it, in seconds.
SESSION_TTL_SECONDS = _env_int("SESSION_TTL_SECONDS", 60 * 60)  # 1 hour
CLEANUP_INTERVAL_SECONDS = _env_int("CLEANUP_INTERVAL_SECONDS", 5 * 60)

# --- Rate limiting -------------------------------------------------------
RATE_LIMIT_UPLOADS_PER_MINUTE = _env_int("RATE_LIMIT_UPLOADS_PER_MINUTE", 30)
RATE_LIMIT_APPLY_PER_MINUTE = _env_int("RATE_LIMIT_APPLY_PER_MINUTE", 90)

# --- Preview ---------------------------------------------------------------
PREVIEW_ROWS = _env_int("PREVIEW_ROWS", 25)
CHART_MAX_POINTS = _env_int("CHART_MAX_POINTS", 500)
CHART_MAX_CATEGORIES = _env_int("CHART_MAX_CATEGORIES", 25)
