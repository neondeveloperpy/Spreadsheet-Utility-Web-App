"""
Security-sensitive helpers: filename sanitization and upload validation.

Design principle used throughout the app: **never** let user-controlled
strings (a filename, a form field) be used directly to build a filesystem
path. Every uploaded/generated file lives under `config.TEMP_DIR`, keyed by
a server-generated random token (see `core.session_store`). These helpers
exist for the *display* filename and for validating what came in, not for
locating files on disk.
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from app import config
from app.core.exceptions import ValidationError

_SAFE_CHARS = re.compile(r"[^A-Za-z0-9 ._-]+")


def secure_filename(filename: str, fallback: str = "file") -> str:
    """Return a filesystem- and display-safe version of a user filename.

    Strips any directory components, collapses unsafe characters, and
    guarantees a non-empty result. This is purely cosmetic/defensive for
    display and for building download filenames -- it is never used to
    locate a file on disk.
    """
    if not filename:
        return fallback

    # Drop any path component the client might have sent (e.g. "../../etc/passwd").
    name = PurePosixPath(filename.replace("\\", "/")).name
    name = _SAFE_CHARS.sub("_", name).strip(" ._")

    return name or fallback


def get_extension(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def validate_extension(filename: str, accept: str | None = None) -> str:
    """Validate a filename's extension against the global allow-list and,
    optionally, a tool-specific `accept` string (e.g. ".csv"). Returns the
    validated, lower-cased extension.
    """
    extension = get_extension(filename)

    if extension not in config.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(config.ALLOWED_EXTENSIONS))
        raise ValidationError(
            f"Unsupported file type '{extension or 'unknown'}'. "
            f"Allowed types: {allowed}."
        )

    if accept:
        tool_allowed = {ext.strip().lower() for ext in accept.split(",") if ext.strip()}
        if tool_allowed and extension not in tool_allowed:
            raise ValidationError(
                f"This tool accepts {accept} files, not '{extension}'."
            )

    return extension


def validate_size(num_bytes: int) -> None:
    if num_bytes <= 0:
        raise ValidationError("The uploaded file is empty.")

    if num_bytes > config.MAX_UPLOAD_SIZE:
        limit_mb = config.MAX_UPLOAD_SIZE / (1024 * 1024)
        raise ValidationError(
            f"File is too large. The maximum upload size is {limit_mb:.0f} MB."
        )


def format_size(num_bytes: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024 or unit == "GB":
            return f"{num_bytes:.1f} {unit}" if unit != "B" else f"{int(num_bytes)} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} GB"
