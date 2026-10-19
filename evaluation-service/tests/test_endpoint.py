import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

GROUND_TRUTH = [
    {"source_field": "emp_no", "ground_truth_schema_field": "employee_id", "difficulty_category": "easy"},
    {"source_field": "mail_address", "ground_truth_schema_field": "email", "difficulty_category": "easy"},
    {"source_field": "monthly_pay", "ground_truth_schema_field": "salary", "difficulty_category": "easy"},
]

PROPOSED_SCHEMA = [
    {"name": "employee_id", "description": "Employee identifier"},
    {"name": "email", "description": "Employee email"},
    {"name": "salary", "description": "Employee monthly salary"},
]

# Chosen so every metric has a DIFFERENT value. If two metrics were wired
# to the wrong keys in evaluate.py, at least one assertion would fail.
MIXED_MAPPINGS = [
    {"source": "emp_no", "target": "employee_id", "confidence": 0.98},   # correct, auto
    {"source": "mail_address", "target": "wrong", "confidence": 0.99},   # wrong, auto
    {"source": "monthly_pay", "target": "salary", "confidence": 0.90},   # correct, review
]


def make_payload(mappings=None, **overrides):
    payload = {
        "dataset_id": "hr_001",
        "model": "test-model",
        "domain": "hr",
        "dataset_metadata": {"rows": 100, "columns": 3, "category": "hr"},
        "ground_truth_schema": GROUND_TRUTH,
        "proposed_schema": PROPOSED_SCHEMA,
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
    metrics = r.json()["metrics"]
    assert metrics["mapping_accuracy"] == pytest.approx(2 / 3)
    assert metrics["coverage"] == pytest.approx(1.0)
    assert metrics["high_confidence_accuracy"] == pytest.approx(0.5)
    assert metrics["human_review_rate"] == pytest.approx(1 / 3)


def test_response_echoes_request_identifiers():
    r = client.post("/evaluate", json=make_payload())
    body = r.json()
    assert body["dataset_id"] == "hr_001"
    assert body["model"] == "test-model"
    assert body["domain"] == "hr"
    assert set(body["metrics"]) == {
        "mapping_accuracy",
        "coverage",
        "high_confidence_accuracy",
        "human_review_rate",
    }


def test_optional_fields_can_be_omitted():
    payload = make_payload()
    del payload["domain"]  # timing is already absent from make_payload
    r = client.post("/evaluate", json=payload)
    assert r.status_code == 200
    assert r.json()["domain"] is None


def test_undefined_metrics_are_serialized_as_null():
    # Logic is covered by the service tests; this checks None -> JSON null.
    r = client.post("/evaluate", json=make_payload(mappings=[]))
    assert r.status_code == 200
    metrics = r.json()["metrics"]
    assert metrics["mapping_accuracy"] is None
    assert metrics["human_review_rate"] is None


@pytest.mark.parametrize(
    "missing_field",
    ["dataset_id", "model", "dataset_metadata", "ground_truth_schema", "mappings"],
)
def test_missing_required_field_returns_422(missing_field):
    payload = make_payload()
    del payload[missing_field]
    assert client.post("/evaluate", json=payload).status_code == 422


def test_confidence_out_of_range_returns_422():
    bad = [{"source": "emp_no", "target": "employee_id", "confidence": 1.5}]
    assert client.post("/evaluate", json=make_payload(mappings=bad)).status_code == 422