from app.models.evaluation import BackendResponse
from app.services.ground_truth_store import store as gt_store
from app.services.response_store import response_store

DATA = BackendResponse.model_validate({"data": {"model": "m", "mappings": []}})


def test_save_get_delete():
    entry = response_store.save(DATA)
    assert response_store.get(entry.id).data == DATA
    assert response_store.delete(entry.id) is True
    assert response_store.get(entry.id) is None


def test_stores_are_independent():
    entry = response_store.save(DATA)
    assert gt_store.get(entry.id) is None