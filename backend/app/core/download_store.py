
"""Temporary in-memory storage for normalized table downloads."""

from dataclasses import dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4


DOWNLOAD_TTL_SECONDS = 30 * 60


@dataclass
class StoredDownload:
    columns: list[str]
    rows: list[dict[str, str | None]]
    filename: str | None
    expires_at: float
    # The /analyze response as JSON, for the download's metadata. It is saved
    # before the download_id exists, so it does not contain one.
    analysis: str | None = None


_downloads: dict[str, StoredDownload] = {}
_lock = Lock()


def _remove_expired_downloads(now: float) -> None:
    expired_ids = [
        download_id
        for download_id, download in _downloads.items()
        if download.expires_at <= now
    ]

    for download_id in expired_ids:
        del _downloads[download_id]


def save_normalized_data(
    columns: list[str],
    rows: list[dict[str, str | None]],
    filename: str | None,
    analysis: str | None = None,
) -> str:
    """Save a normalized table and return its download identifier."""
    now = monotonic()
    download_id = uuid4().hex

    stored_download = StoredDownload(
        columns=list(columns),
        rows=[dict(row) for row in rows],
        filename=filename,
        expires_at=now + DOWNLOAD_TTL_SECONDS,
        analysis=analysis,
    )

    with _lock:
        _remove_expired_downloads(now)
        _downloads[download_id] = stored_download

    return download_id


def get_normalized_data(
    download_id: str,
) -> StoredDownload | None:
    """Return a saved table, or None if missing or expired."""
    now = monotonic()

    with _lock:
        _remove_expired_downloads(now)
        return _downloads.get(download_id)
