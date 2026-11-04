"""Read an uploaded file's bytes without trusting the client's declared size.

Reads in chunks and aborts as soon as the configured cap is exceeded,
rather than buffering an arbitrarily large upload into memory before
checking its size.
"""
from __future__ import annotations

from app import config
from app.core.exceptions import ValidationError

_CHUNK_SIZE = 1024 * 1024  # 1 MB


async def read_upload_capped(upload_file, max_bytes: int = None) -> bytes:
    max_bytes = max_bytes if max_bytes is not None else config.MAX_UPLOAD_SIZE

    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload_file.read(_CHUNK_SIZE)
        if not chunk:
            break

        total += len(chunk)
        if total > max_bytes:
            limit_mb = max_bytes / (1024 * 1024)
            raise ValidationError(
                f"File is too large. The maximum upload size is {limit_mb:.0f} MB."
            )

        chunks.append(chunk)

    return b"".join(chunks)
