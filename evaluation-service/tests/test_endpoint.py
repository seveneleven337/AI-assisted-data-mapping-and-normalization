# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

import pytest
from fastapi.testclient import TestClient
from tests.helpers import post_evaluate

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
    r = post_evaluate(client, make_payload())
    assert r.status_code == 200
    m = r.json()["mapping_metrics"]
    assert m["mapping_accuracy"] == pytest.approx(2 / 3)
    assert m["coverage"] == pytest.approx(3 / 7)
    assert m["high_confidence_accuracy"] == pytest.approx(0.5)
    assert m["human_review_rate"] == pytest.approx(1 / 3)


def test_response_matches_contract():
    body = post_evaluate(client, make_payload()).json()
    assert body["model"] == "test-model"
    assert set(body) == {
        "model", "domain_knowledge_used", "mapping_metrics", "category_accuracy", "mapping_results", "unmapped_sources", "value_metrics", "warnings", "success_criteria", "value_success_criteria", "processing", "timing",
    }
    assert set(body["mapping_metrics"]) == {
        "mapping_accuracy", "coverage", "high_confidence_accuracy", "human_review_rate",
    }


def test_undefined_metrics_are_serialized_as_null():
    m = post_evaluate(client, make_payload(mappings=[])).json()["mapping_metrics"]
    assert m["mapping_accuracy"] is None
    assert m["human_review_rate"] is None


def test_missing_data_returns_422():
    assert post_evaluate(client, {"status": True}).status_code == 422


@pytest.mark.parametrize("field", ["model", "mappings"])
def test_missing_data_field_returns_422(field):
    payload = make_payload()
    del payload["data"][field]
    assert post_evaluate(client, payload).status_code == 422


def test_confidence_out_of_range_returns_422():
    bad = [{"source": "Employee_ID", "target": "employee_id", "confidence": 1.5}]
    assert post_evaluate(client, make_payload(mappings=bad)).status_code == 422


def test_mapping_results_in_response():
    results = post_evaluate(client, make_payload()).json()["mapping_results"]
    assert len(results) == 3
    assert results[1]["source"] == "Full_Name"
    assert results[1]["correct"] is False
    assert results[1]["expected"] == ["employee_name", "full_name"]
    assert results[2]["needs_review"] is True      # Salary at 0.90


def test_results_agree_with_metrics():
    body = post_evaluate(client, make_payload()).json()
    results = body["mapping_results"]
    accuracy = sum(r["correct"] for r in results) / len(results)
    review = sum(r["needs_review"] for r in results) / len(results)
    assert accuracy == pytest.approx(body["mapping_metrics"]["mapping_accuracy"])
    assert review == pytest.approx(body["mapping_metrics"]["human_review_rate"])


def test_unmapped_sources_in_response():
    body = post_evaluate(client, make_payload()).json()
    # MIXED_MAPPINGS covers 3 of the 7 benchmark columns
    assert body["unmapped_sources"] == ["Role", "Department", "Join_Date", "Status"]


def test_unmapped_agrees_with_coverage():
    body = post_evaluate(client, make_payload()).json()
    assert 1 - len(body["unmapped_sources"]) / 7 == pytest.approx(body["mapping_metrics"]["coverage"])


def test_category_accuracy_in_response():
    ca = post_evaluate(client, make_payload()).json()["category_accuracy"]
    # MIXED_MAPPINGS: Employee_ID ok, Full_Name wrong, Salary ok. All three are "easy"
    assert ca["easy"] == {"accuracy": pytest.approx(2 / 3), "correct": 2, "total": 3}
    assert ca["synonym"] == {"accuracy": None, "correct": 0, "total": 0}


def test_category_totals_agree_with_overall_accuracy():
    body = post_evaluate(client, make_payload()).json()
    correct = sum(c["correct"] for c in body["category_accuracy"].values())
    total = sum(c["total"] for c in body["category_accuracy"].values())
    assert correct / total == pytest.approx(body["mapping_metrics"]["mapping_accuracy"])


# def test_schema_metrics_null_without_proposed_schema():
#     r = post_evaluate(client, make_payload())
#     assert r.status_code == 200
#     assert r.json()["schema_metrics"] is None

def test_unknown_ground_truth_id_returns_404():
    r = client.post("/evaluate", params={"ground_truth_id": "nope"}, json=make_payload())
    assert r.status_code == 404

def test_missing_ground_truth_id_returns_422():
    r = client.post("/evaluate", json=make_payload())
    assert r.status_code == 422

def test_same_response_scored_against_two_ground_truths():
    # Ground truth is per request: the same AI output gets different scores
    base = "source,Role\naccepted_names,{}\ncategory,synonym\n"
    payload = {"data": {"model": "m", "mappings": [
        {"source": "Role", "target": "occupation", "confidence": 0.98}]}}

    def accuracy(names):
        r = post_evaluate(client, payload, base.format(names).encode())
        return r.json()["mapping_metrics"]["mapping_accuracy"]

    assert accuracy("job_title") == 0.0
    assert accuracy("job_title|occupation") == 1.0

def test_timing_is_reported():
    t = post_evaluate(client, make_payload()).json()["timing"]
    assert set(t) == {"evaluation_ms"}
    assert isinstance(t["evaluation_ms"], float)
    assert 0 <= t["evaluation_ms"] < 5000   # generous bound, avoids flaky failures

def test_mismatched_ground_truth_warns_but_still_scores():
    gt = b"source,Other\naccepted_names,x\ncategory,easy\n"
    r = post_evaluate(client, make_payload(), gt)
    body = r.json()
    assert r.status_code == 200
    assert [w["code"] for w in body["warnings"]] == ["no_matching_sources"]
    assert body["mapping_metrics"]["mapping_accuracy"] == 0.0

def test_processing_in_response():
    payload = make_payload()
    payload["data"]["time"] = {"preprocessing_ms": 100, "gemini_ms": 800, "postprocessing_ms": 100}
    payload["data"]["summary"] = {"rows": 50}
    p = post_evaluate(client, payload).json()["processing"]
    assert p["total_ms"] == 1000
    assert p["per_mapping_ms"] == pytest.approx(1000 / 3, abs=0.001)    # 3 mappings
    assert p["per_row_ms"] == 20

def test_processing_is_null_without_backend_timing():
    assert post_evaluate(client, make_payload()).json()["processing"] is None

def test_success_criteria_in_response():
    sc = post_evaluate(client, make_payload()).json()["success_criteria"]
    # MIXED_MAPPINGS: accuracy 2/3 fails every tier
    assert sc["highest_tier"] is None
    assert [t["name"] for t in sc["tiers"]] == ["minimum", "target", "excellent"]
    assert sc["tiers"][0]["status"] == "not_met"

def test_domain_knowledge_flag_in_response():
    payload = make_payload()
    assert post_evaluate(client, payload).json()["domain_knowledge_used"] is None   # no domain block
    payload["data"]["domain"] = {"sent": True, "name": "hr", "has_knowledge": True}
    assert post_evaluate(client, payload).json()["domain_knowledge_used"] is True
    payload["data"]["domain"] = {"sent": False}
    assert post_evaluate(client, payload).json()["domain_knowledge_used"] is False

VALUE_GT = (b"source,Employee_ID,Status\naccepted_names,employee_id,employment_status\ncategory,easy,easy\n"
            b"format,integer,closed:Active|On Leave|Terminated\n")


def test_value_metrics_in_response():
    payload = {"data": {
        "model": "m",
        "mappings": [{"source": "Employee_ID", "target": "employee_id", "confidence": 0.98},
                     {"source": "Status", "target": "employment_status", "confidence": 0.97}],
        "normalized": {"columns": ["employee_id", "employment_status"],
                       "rows": [{"employee_id": "1000", "employment_status": "Active"},
                                {"employee_id": "EMP-1", "employment_status": "Working"}]},
    }}
    vm = post_evaluate(client, payload, VALUE_GT).json()["value_metrics"]
    cols = {c["source"]: c for c in vm["per_column"]}
    assert vm["rows_evaluated"] == 2 and vm["fully_conformant_rows"] == 0.5
    assert cols["Employee_ID"]["error_types"] == {"not_integer": 1}
    assert cols["Status"]["error_types"] == {"not_in_set": 1}
    sc = post_evaluate(client, payload, VALUE_GT).json()["value_success_criteria"]
    assert sc["highest_tier"] is None            # rows 50%, weakest column 50%: below most thresholds
    assert [t["name"] for t in sc["tiers"]] == ["minimum", "target", "excellent"]


def test_value_metrics_null_without_normalized_rows():
    assert post_evaluate(client, make_payload()).json()["value_metrics"] is None
    assert post_evaluate(client, make_payload()).json()["value_success_criteria"] is None