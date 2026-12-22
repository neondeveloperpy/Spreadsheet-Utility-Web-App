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
APP_VERSION = "2.1.0"

# Public origin used for canonical URLs, the sitemap, and structured data.
# Set TABULAFLOW_SITE_URL=https://your-domain.com in production.
SITE_URL = os.environ.get("TABULAFLOW_SITE_URL", "http://localhost:5001").rstrip("/")
# Beta/staging switch: TABULAFLOW_NOINDEX=1 tells every search engine to stay
# away (robots.txt disallows everything and every page gets a noindex tag).
NOINDEX = os.environ.get("TABULAFLOW_NOINDEX", "").strip().lower() in {"1", "true", "yes", "on"}
DEFAULT_DESCRIPTION = (
    "Convert marketplace payout CSVs, bank statement PDFs and order exports into "
    "QuickBooks and Xero files, with a reconciliation check before you download."
)

DEBUG = _env_bool("DEBUG", False)

# --- Upload safety -----------------------------------------------------
MAX_UPLOAD_SIZE = _env_int("MAX_UPLOAD_SIZE", 25 * 1024 * 1024)  # 25 MB
MAX_ROWS = _env_int("MAX_ROWS", 250_000)
MAX_COLUMNS = _env_int("MAX_COLUMNS", 500)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".tsv", ".json", ".pdf"}

# Files are deleted right after they are downloaded. This TTL is only the
# safety net for files that are uploaded but never downloaded: the background
# janitor deletes those after this many seconds.
SESSION_TTL_SECONDS = _env_int("SESSION_TTL_SECONDS", 30 * 60)  # 30 minutes
CLEANUP_INTERVAL_SECONDS = _env_int("CLEANUP_INTERVAL_SECONDS", 5 * 60)

# --- Rate limiting -------------------------------------------------------
RATE_LIMIT_UPLOADS_PER_MINUTE = _env_int("RATE_LIMIT_UPLOADS_PER_MINUTE", 30)
RATE_LIMIT_APPLY_PER_MINUTE = _env_int("RATE_LIMIT_APPLY_PER_MINUTE", 90)

# --- Preview ---------------------------------------------------------------
PREVIEW_ROWS = _env_int("PREVIEW_ROWS", 25)
CHART_MAX_POINTS = _env_int("CHART_MAX_POINTS", 500)
CHART_MAX_CATEGORIES = _env_int("CHART_MAX_CATEGORIES", 25)
