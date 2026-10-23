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


def make_payload(mappings=None):
    return {
        "status": True,
        "code": 200,
        "data": {
            "model": "test-model",
            "mappings": MIXED_MAPPINGS if mappings is None else mappings,
        },
    }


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


def test_response_matches_contract():
    body = client.post("/evaluate", json=make_payload()).json()
    assert body["model"] == "test-model"
    assert set(body) == {"model", "mapping_metrics", "category_accuracy", "mapping_results", "unmapped_sources", "schema_metrics",
                         }
    assert set(body["mapping_metrics"]) == {
        "mapping_accuracy", "coverage", "high_confidence_accuracy", "human_review_rate",
    }


def test_undefined_metrics_are_serialized_as_null():
    m = client.post("/evaluate", json=make_payload(mappings=[])).json()["mapping_metrics"]
    assert m["mapping_accuracy"] is None
    assert m["human_review_rate"] is None


def test_missing_data_returns_422():
    assert client.post("/evaluate", json={"status": True}).status_code == 422


@pytest.mark.parametrize("field", ["model", "mappings"])
def test_missing_data_field_returns_422(field):
    payload = make_payload()
    del payload["data"][field]
    assert client.post("/evaluate", json=payload).status_code == 422


def test_confidence_out_of_range_returns_422():
    bad = [{"source": "Employee_ID", "target": "employee_id", "confidence": 1.5}]
    assert client.post("/evaluate", json=make_payload(mappings=bad)).status_code == 422


def test_mapping_results_in_response():
    results = client.post("/evaluate", json=make_payload()).json()["mapping_results"]
    assert len(results) == 3
    assert results[1]["source"] == "Full_Name"
    assert results[1]["correct"] is False
    assert results[1]["expected"] == ["employee_name", "full_name"]
    assert results[2]["needs_review"] is True      # Salary at 0.90


def test_results_agree_with_metrics():
    body = client.post("/evaluate", json=make_payload()).json()
    results = body["mapping_results"]
    accuracy = sum(r["correct"] for r in results) / len(results)
    review = sum(r["needs_review"] for r in results) / len(results)
    assert accuracy == pytest.approx(body["mapping_metrics"]["mapping_accuracy"])
    assert review == pytest.approx(body["mapping_metrics"]["human_review_rate"])


def test_unmapped_sources_in_response():
    body = client.post("/evaluate", json=make_payload()).json()
    # MIXED_MAPPINGS covers 3 of the 7 benchmark columns
    assert body["unmapped_sources"] == ["Role", "Department", "Join_Date", "Status"]


def test_unmapped_agrees_with_coverage():
    body = client.post("/evaluate", json=make_payload()).json()
    assert 1 - len(body["unmapped_sources"]) / 7 == pytest.approx(body["mapping_metrics"]["coverage"])


def test_category_accuracy_in_response():
    ca = client.post("/evaluate", json=make_payload()).json()["category_accuracy"]
    # MIXED_MAPPINGS: Employee_ID ok, Full_Name wrong, Salary ok. All three are "easy"
    assert ca["easy"] == {"accuracy": pytest.approx(2 / 3), "correct": 2, "total": 3}
    assert ca["synonym"] == {"accuracy": None, "correct": 0, "total": 0}


def test_category_totals_agree_with_overall_accuracy():
    body = client.post("/evaluate", json=make_payload()).json()
    correct = sum(c["correct"] for c in body["category_accuracy"].values())
    total = sum(c["total"] for c in body["category_accuracy"].values())
    assert correct / total == pytest.approx(body["mapping_metrics"]["mapping_accuracy"])


def test_schema_metrics_null_without_proposed_schema():
    r = client.post("/evaluate", json=make_payload())
    assert r.status_code == 200
    assert r.json()["schema_metrics"] is None