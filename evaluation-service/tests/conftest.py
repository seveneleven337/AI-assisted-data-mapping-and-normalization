import pytest

from app.services.ground_truth_store import store
from app.services.response_store import response_store


@pytest.fixture(autouse=True)
def clean_stores():
    store.clear()
    response_store.clear()
    yield
    store.clear()
    response_store.clear()