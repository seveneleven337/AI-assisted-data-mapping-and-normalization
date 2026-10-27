import secrets
import threading
import time
from dataclasses import dataclass
from typing import Callable

from app.models.ground_truth import GroundTruthFile

TTL_SECONDS = 10 * 60 * 60
MAX_ENTRIES = 50


@dataclass(frozen=True)
class StoredGroundTruth:
    id: str
    data: GroundTruthFile
    expires_at: float  # unix timestamp


class GroundTruthStore:
    def __init__(self, ttl: float = TTL_SECONDS, max_entries: int = MAX_ENTRIES,
                 clock: Callable[[], float] = time.time):
        self._ttl, self._max, self._clock = ttl, max_entries, clock
        self._items: dict[str, StoredGroundTruth] = {}
        self._lock = threading.Lock()

    def _purge(self) -> None:
        now = self._clock()
        for key in [k for k, v in self._items.items() if v.expires_at <= now]:
            del self._items[key]

    def save(self, data: GroundTruthFile) -> StoredGroundTruth:
        with self._lock:
            self._purge()
            while len(self._items) >= self._max:          # evict the oldest
                del self._items[next(iter(self._items))]
            entry = StoredGroundTruth(secrets.token_urlsafe(16), data, self._clock() + self._ttl)
            self._items[entry.id] = entry
            return entry

    def get(self, ground_truth_id: str) -> StoredGroundTruth | None:
        with self._lock:
            self._purge()
            return self._items.get(ground_truth_id)

    def delete(self, ground_truth_id: str) -> bool:
        with self._lock:
            self._purge()
            return self._items.pop(ground_truth_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


store = GroundTruthStore()