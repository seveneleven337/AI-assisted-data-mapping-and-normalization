import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Distinct value per metric, so swapped keys in evaluate.py would fail.
# Sources must exist in app/ground_truth/hr_001/mappings.csv
MIXED_MAPPINGS = [
    {"source": "Employee_ID", "target": "employee_id", "confidence": 0.98},  # correct, auto
    {"source": "Full_Name", "target": "wrong", "confidence": 0.99},          # wrong, auto
    {"source": "Salary", "target": "salary", "confidence": 0.90},            # correct, review
]


def make_payload(mappings=None, **overrides):
    payload = {
        "dataset_id": "hr_001",
        "model": "test-model",
        "domain": "hr",
        "dataset_metadata": {"rows": 100, "columns": 7, "category": "hr"},
        "mappings": MIXED_MAPPINGS if mappings is None else mappings,
    }
    payload.update(overrides)
    return payload


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_each_metric_is_wired_to_the_right_key():
    r = client.post("/evaluate", json=make_payload())
    assert r.status_code == 200
    m = r.json()["mapping_metrics"]
    assert m["mapping_accuracy"] == pytest.approx(2 / 3)
    assert m["coverage"] == pytest.approx(3 / 7)
    assert m["high_confidence_accuracy"] == pytest.approx(0.5)
    assert m["human_review_rate"] == pytest.approx(1 / 3)


def test_response_echoes_request_identifiers():
    body = client.post("/evaluate", json=make_payload()).json()
    assert body["dataset_id"] == "hr_001"
    assert body["model"] == "test-model"
    assert body["domain"] == "hr"
    assert set(body["mapping_metrics"]) == {
        "mapping_accuracy", "coverage", "high_confidence_accuracy", "human_review_rate",
    }


def test_optional_fields_can_be_omitted():
    payload = make_payload()
    del payload["domain"]
    r = client.post("/evaluate", json=payload)
    assert r.status_code == 200
    assert r.json()["domain"] is None


def test_undefined_metrics_are_serialized_as_null():
    m = client.post("/evaluate", json=make_payload(mappings=[])).json()["mapping_metrics"]
    assert m["mapping_accuracy"] is None
    assert m["human_review_rate"] is None


def test_unknown_dataset_returns_404():
    assert client.post("/evaluate", json=make_payload(dataset_id="does_not_exist")).status_code == 404


@pytest.mark.parametrize("missing_field", ["dataset_id", "model", "dataset_metadata", "mappings"])
def test_missing_required_field_returns_422(missing_field):
    payload = make_payload()
    del payload[missing_field]
    assert client.post("/evaluate", json=payload).status_code == 422


def test_confidence_out_of_range_returns_422():
    bad = [{"source": "Employee_ID", "target": "employee_id", "confidence": 1.5}]
    assert client.post("/evaluate", json=make_payload(mappings=bad)).status_code == 422