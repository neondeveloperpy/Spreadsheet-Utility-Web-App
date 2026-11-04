"""
DatasetStore: the single place that maps an opaque, server-generated
token to a file on disk.

This exists to close a real vulnerability present in earlier versions of
this app, where the raw filesystem path of a temp file was round-tripped
to the browser in a hidden form field and read back on the next request
(`Path(form["temp_file"])`). A visitor could edit that hidden field and
ask the server to read or overwrite an arbitrary path.

Instead, every uploaded file or generated result is registered here under
a random UUID token. Templates/forms only ever see the token. Routes
resolve the token back to a `DatasetRecord` through `DatasetStore.get`,
which also enforces expiry. Nothing derived from user input is ever used
to build a `Path`.
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app import config
from app.core.exceptions import DatasetNotFoundError

config.TEMP_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class DatasetRecord:
    token: str
    path: Path
    display_name: str
    extension: str
    created_at: float = field(default_factory=time.time)
    # Chain of tool slugs applied so far, purely for UX/telemetry.
    history: tuple[str, ...] = ()

    def is_expired(self, ttl: int) -> bool:
        return (time.time() - self.created_at) > ttl


class DatasetStore:
    """Thread-safe token -> DatasetRecord registry backed by TEMP_DIR."""

    def __init__(self, temp_dir: Path, ttl_seconds: int):
        self._temp_dir = temp_dir
        self._ttl = ttl_seconds
        self._records: dict[str, DatasetRecord] = {}
        self._lock = threading.Lock()

    def _new_path(self, extension: str) -> Path:
        token = uuid.uuid4().hex
        return self._temp_dir / f"{token}{extension}"

    def create(self, data: bytes, display_name: str, extension: str) -> DatasetRecord:
        """Persist raw bytes and register a brand-new token for them."""
        path = self._new_path(extension)
        path.write_bytes(data)

        record = DatasetRecord(
            token=path.stem,
            path=path,
            display_name=display_name,
            extension=extension,
        )

        with self._lock:
            self._records[record.token] = record

        return record

    def register_result(
        self,
        path: Path,
        display_name: str,
        extension: str,
        history: tuple[str, ...] = (),
    ) -> DatasetRecord:
        """Register a file that a tool already wrote inside TEMP_DIR."""
        record = DatasetRecord(
            token=path.stem,
            path=path,
            display_name=display_name,
            extension=extension,
            history=history,
        )
        with self._lock:
            self._records[record.token] = record
        return record

    def get(self, token: str) -> DatasetRecord:
        with self._lock:
            record = self._records.get(token)

        if record is None:
            raise DatasetNotFoundError(
                "That file has expired or could not be found. Please upload it again."
            )

        if record.is_expired(self._ttl) or not record.path.exists():
            self._discard(token)
            raise DatasetNotFoundError(
                "That file has expired. Please upload it again."
            )

        return record

    def new_token(self) -> str:
        return uuid.uuid4().hex

    def path_for_new_token(self, extension: str) -> tuple[str, Path]:
        """Reserve a fresh token/path pair without writing anything yet."""
        path = self._new_path(extension)
        return path.stem, path

    def discard(self, token: str) -> None:
        """Explicitly delete a record and its file (e.g. after a failed
        validation immediately following upload)."""
        self._discard(token)

    def _discard(self, token: str) -> None:
        with self._lock:
            record = self._records.pop(token, None)
        if record is not None:
            record.path.unlink(missing_ok=True)

    def sweep_expired(self) -> int:
        """Delete expired records/files. Returns the number removed."""
        with self._lock:
            expired = [
                token
                for token, record in self._records.items()
                if record.is_expired(self._ttl) or not record.path.exists()
            ]

        for token in expired:
            self._discard(token)

        return len(expired)

    def sweep_orphans(self) -> int:
        """Delete any file in TEMP_DIR that isn't tracked by a live record.

        Defends against interrupted writes / restarts leaving stray files.
        """
        with self._lock:
            known_paths = {record.path for record in self._records.values()}

        removed = 0
        for path in self._temp_dir.glob("*"):
            if path.is_file() and path not in known_paths:
                age = time.time() - path.stat().st_mtime
                if age > self._ttl:
                    path.unlink(missing_ok=True)
                    removed += 1

        return removed


store = DatasetStore(config.TEMP_DIR, config.SESSION_TTL_SECONDS)
