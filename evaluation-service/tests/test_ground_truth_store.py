from app.models.ground_truth import GroundTruthFile
from app.services.ground_truth_store import GroundTruthStore


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


def data():
    return GroundTruthFile(items=[], columns=[], rows=[])


def test_save_and_get():
    store = GroundTruthStore()
    a, b = store.save(data()), store.save(data())
    assert a.id != b.id and len(a.id) >= 20
    assert store.get(a.id).data == a.data


def test_entries_expire():
    clock = Clock()
    store = GroundTruthStore(ttl=100, clock=clock)
    entry = store.save(data())
    clock.now += 99
    assert store.get(entry.id) is not None
    clock.now += 2
    assert store.get(entry.id) is None


def test_delete():
    store = GroundTruthStore()
    entry = store.save(data())
    assert store.delete(entry.id) is True
    assert store.delete(entry.id) is False
    assert store.get(entry.id) is None


def test_oldest_is_evicted_at_the_limit():
    store = GroundTruthStore(max_entries=2)
    a, b, c = store.save(data()), store.save(data()), store.save(data())
    assert store.get(a.id) is None
    assert store.get(b.id) is not None and store.get(c.id) is not None


def test_expired_entries_do_not_count_toward_the_limit():
    clock = Clock()
    store = GroundTruthStore(ttl=10, max_entries=2, clock=clock)
    a, b = store.save(data()), store.save(data())
    clock.now += 11
    c = store.save(data())
    assert store.get(c.id) is not None and store.get(a.id) is None