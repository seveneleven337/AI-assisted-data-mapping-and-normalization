import secrets
import threading
import time
from dataclasses import dataclass
from typing import Callable, Generic, TypeVar

T = TypeVar("T")

TTL_SECONDS = 10 * 60 * 60
MAX_ENTRIES = 50


@dataclass(frozen=True)
class StoredItem(Generic[T]):
    id: str
    data: T
    expires_at: float  # unix timestamp


class ExpiringStore(Generic[T]):
    def __init__(self, ttl: float = TTL_SECONDS, max_entries: int = MAX_ENTRIES,
                 clock: Callable[[], float] = time.time):
        self._ttl, self._max, self._clock = ttl, max_entries, clock
        self._items: dict[str, StoredItem[T]] = {}
        self._lock = threading.Lock()

    def _purge(self) -> None:
        now = self._clock()
        for key in [k for k, v in self._items.items() if v.expires_at <= now]:
            del self._items[key]

    def save(self, data: T) -> StoredItem[T]:
        with self._lock:
            self._purge()
            while len(self._items) >= self._max:          # evict the oldest
                del self._items[next(iter(self._items))]
            entry = StoredItem(secrets.token_urlsafe(16), data, self._clock() + self._ttl)
            self._items[entry.id] = entry
            return entry

    def get(self, item_id: str) -> StoredItem[T] | None:
        with self._lock:
            self._purge()
            return self._items.get(item_id)

    def delete(self, item_id: str) -> bool:
        with self._lock:
            self._purge()
            return self._items.pop(item_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._items.clear()