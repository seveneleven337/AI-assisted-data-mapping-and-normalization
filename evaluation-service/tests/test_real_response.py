import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_real():
    return json.loads((FIXTURES / "backend_response_real_001.json").read_text(encoding="utf-8"))


def evaluate(backend):
    r = client.post("/evaluate", json=backend)
    assert r.status_code == 200
    return r.json()["mapping_metrics"]


def set_target(backend, source, target):
    for m in backend["data"]["mappings"]:
        if m["source"] == source:
            m["target"] = target


def test_real_response_scores_perfectly():
    # AI targets role / join_date / status are accepted synonyms in mappings.csv.
    # Salary sits exactly at 0.95, which is auto-accepted (>=), so review rate is 0.
    m = evaluate(load_real())
    assert m == {
        "mapping_accuracy": 1.0,
        "coverage": 1.0,
        "high_confidence_accuracy": 1.0,
        "human_review_rate": 0.0,
    }


def test_real_response_envelope_is_parsed():
    r = client.post("/evaluate", json=load_real())
    assert r.json()["model"] == "gemini-3.8-flash"


@pytest.mark.parametrize(
    "source,target",
    [
        ("Employee_ID", "employee_number"),
        ("Full_Name", "employee_name"),
        ("Role", "job_title"), ("Role", "job_role"), ("Role", "position"),
        ("Department", "department_name"),
        ("Salary", "wage"), ("Salary", "pay"),
        ("Join_Date", "hire_date"), ("Join_Date", "start_date"),
        ("Status", "employment_status"),
    ],
)
def test_every_accepted_name_is_correct(source, target):
    backend = copy.deepcopy(load_real())
    set_target(backend, source, target)
    assert evaluate(backend)["mapping_accuracy"] == 1.0


@pytest.mark.parametrize(
    "source,target",
    [
        ("Employee_ID", "id"),            # too generic
        ("Full_Name", "name"),            # could mean first name only
        ("Salary", "monthly_salary"),     # claims a period the data doesn't state
        ("Role", "Role"),                 # wrong case: matching is case-sensitive
    ],
)
def test_names_outside_the_list_are_wrong(source, target):
    backend = copy.deepcopy(load_real())
    set_target(backend, source, target)
    assert evaluate(backend)["mapping_accuracy"] == pytest.approx(6 / 7)


def test_unlisted_name_is_wrong():
    backend = copy.deepcopy(load_real())
    set_target(backend, "Role", "occupation")  # not in "job_title|role"
    m = evaluate(backend)
    assert m["mapping_accuracy"] == pytest.approx(6 / 7)
    assert m["high_confidence_accuracy"] == pytest.approx(6 / 7)  # confidently wrong
    assert m["coverage"] == 1.0


def test_swapped_targets_are_caught():
    backend = copy.deepcopy(load_real())
    set_target(backend, "Role", "department")
    set_target(backend, "Department", "role")
    assert evaluate(backend)["mapping_accuracy"] == pytest.approx(5 / 7)


def test_ignored_backend_fields_do_not_affect_scores():
    # The backend's own summary must never influence the evaluation
    backend = copy.deepcopy(load_real())
    backend["data"]["summary"]["review_required"] = 99
    for m in backend["data"]["mappings"]:
        m["status"] = "needs_review"
    assert evaluate(backend)["human_review_rate"] == 0.0


def test_real_response_results():
    results = client.post("/evaluate", json=load_real()).json()["mapping_results"]
    assert len(results) == 7
    assert all(r["correct"] for r in results)
    role = next(r for r in results if r["source"] == "Role")
    assert role["target"] == "role"
    assert role["expected"] == ["job_role", "job_title", "position", "role"]
    assert role["difficulty_category"] == "synonym"


def test_real_response_has_no_unmapped_sources():
    assert client.post("/evaluate", json=load_real()).json()["unmapped_sources"] == []


def test_dropped_mapping_is_reported_unmapped():
    backend = copy.deepcopy(load_real())
    backend["data"]["mappings"] = [x for x in backend["data"]["mappings"] if x["source"] != "Salary"]
    body = client.post("/evaluate", json=backend).json()
    assert body["unmapped_sources"] == ["Salary"]
    assert body["mapping_metrics"]["coverage"] == pytest.approx(6 / 7)


def test_real_response_category_accuracy():
    ca = client.post("/evaluate", json=load_real()).json()["category_accuracy"]
    assert ca["easy"]["correct"] == 4 and ca["easy"]["total"] == 4
    assert ca["synonym"]["correct"] == 3 and ca["synonym"]["total"] == 3


def test_synonym_failure_is_isolated():
    backend = copy.deepcopy(load_real())
    set_target(backend, "Role", "occupation")
    ca = client.post("/evaluate", json=backend).json()["category_accuracy"]
    assert ca["easy"]["accuracy"] == 1.0
    assert ca["synonym"]["accuracy"] == pytest.approx(2 / 3)