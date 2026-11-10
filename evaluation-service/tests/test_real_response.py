# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tests.helpers import post_evaluate, REAL_RESPONSE_FILE

from app.main import app

client = TestClient(app)
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_real():
    return json.loads((REAL_RESPONSE_FILE).read_text(encoding="utf-8"))


def evaluate(backend):
    r = post_evaluate(client, backend)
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
    r = post_evaluate(client, load_real())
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
    results = post_evaluate(client, load_real()).json()["mapping_results"]
    assert len(results) == 7
    assert all(r["correct"] for r in results)
    role = next(r for r in results if r["source"] == "Role")
    assert role["target"] == "role"
    assert role["expected"] == ["job_role", "job_title", "position", "role"]
    assert role["difficulty_category"] == "synonym"


def test_real_response_has_no_unmapped_sources():
    assert post_evaluate(client, load_real()).json()["unmapped_sources"] == []


def test_dropped_mapping_is_reported_unmapped():
    backend = copy.deepcopy(load_real())
    backend["data"]["mappings"] = [x for x in backend["data"]["mappings"] if x["source"] != "Salary"]
    body = post_evaluate(client, backend).json()
    assert body["unmapped_sources"] == ["Salary"]
    assert body["mapping_metrics"]["coverage"] == pytest.approx(6 / 7)


def test_real_response_category_accuracy():
    ca = post_evaluate(client, load_real()).json()["category_accuracy"]
    assert ca["easy"]["correct"] == 4 and ca["easy"]["total"] == 4
    assert ca["synonym"]["correct"] == 3 and ca["synonym"]["total"] == 3


def test_synonym_failure_is_isolated():
    backend = copy.deepcopy(load_real())
    set_target(backend, "Role", "occupation")
    ca = post_evaluate(client, backend).json()["category_accuracy"]
    assert ca["easy"]["accuracy"] == 1.0
    assert ca["synonym"]["accuracy"] == pytest.approx(2 / 3)


# def test_real_response_schema_metrics():
#     sm = post_evaluate(client, load_real()).json()["schema_metrics"]
#     pa = sm["proposal_accuracy"]
#     assert (pa["name_accuracy"], pa["concept_recall"], pa["concept_precision"]) == (1.0, 1.0, 1.0)
#     assert pa["missed_concepts"] == [] and pa["extra_fields"] == []
#     assert sm["consistency"] == {"score": 1.0, "is_consistent": True, "issues": []}


# def test_real_response_without_schema_still_evaluates():
#     backend = copy.deepcopy(load_real())
#     del backend["data"]["proposed_schema"]
#     r = post_evaluate(client, backend)
#     assert r.status_code == 200
#     assert r.json()["schema_metrics"] is None
#     assert r.json()["mapping_metrics"]["mapping_accuracy"] == 1.0


# def test_schema_and_mappings_can_disagree():
#     # Mapping says Role -> role, but the schema calls the field "occupation"
#     backend = copy.deepcopy(load_real())
#     for fld in backend["data"]["proposed_schema"]["fields"]:
#         if fld["name"] == "role":
#             fld["name"] = "occupation"
#     sm = post_evaluate(client, backend).json()["schema_metrics"]
#     assert sm["proposal_accuracy"]["name_accuracy"] == pytest.approx(6 / 7)
#     assert sm["consistency"]["score"] == pytest.approx(12 / 14)
#     assert {i["type"] for i in sm["consistency"]["issues"]} == {
#         "unknown_target", "unused_field", "source_not_mapped",
#     }


# def test_consistently_wrong_name_is_caught_by_accuracy_not_consistency():
#     # Mapping and schema both say "occupation": consistent, but not an accepted name
#     backend = copy.deepcopy(load_real())
#     set_target(backend, "Role", "occupation")
#     for fld in backend["data"]["proposed_schema"]["fields"]:
#         if fld["name"] == "role":
#             fld["name"] = "occupation"
#     body = post_evaluate(client, backend).json()
#     assert body["schema_metrics"]["consistency"]["score"] == 1.0
#     assert body["schema_metrics"]["proposal_accuracy"]["name_accuracy"] == pytest.approx(6 / 7)
#     assert body["mapping_metrics"]["mapping_accuracy"] == pytest.approx(6 / 7)


# def test_dropped_field_is_a_missed_concept():
#     backend = copy.deepcopy(load_real())
#     backend["data"]["proposed_schema"]["fields"] = [
#         x for x in backend["data"]["proposed_schema"]["fields"] if x["name"] != "salary"
#     ]
#     sm = post_evaluate(client, backend).json()["schema_metrics"]
#     assert sm["proposal_accuracy"]["concept_recall"] == pytest.approx(6 / 7)
#     assert sm["proposal_accuracy"]["missed_concepts"] == ["Salary"]
#     assert sm["consistency"]["score"] == pytest.approx(12 / 13)


# def test_real_response_schema_category_accuracy():
#     ca = post_evaluate(client, load_real()).json()["schema_metrics"]["category_accuracy"]
#     assert ca["easy"] == {
#         "name_accuracy": 1.0, "correct": 4, "total": 4,
#         "concept_recall": 1.0, "covered": 4, "concept_total": 4,
#     }
#     assert ca["synonym"] == {
#         "name_accuracy": 1.0, "correct": 3, "total": 3,
#         "concept_recall": 1.0, "covered": 3, "concept_total": 3,
#     }


# def test_schema_synonym_failure_is_isolated():
#     backend = copy.deepcopy(load_real())
#     for fld in backend["data"]["proposed_schema"]["fields"]:
#         if fld["name"] == "role":
#             fld["name"] = "occupation"
#     ca = post_evaluate(client, backend).json()["schema_metrics"]["category_accuracy"]
#     assert ca["easy"]["name_accuracy"] == 1.0
#     assert ca["synonym"]["name_accuracy"] == pytest.approx(2 / 3)
#     assert ca["synonym"]["concept_recall"] == 1.0   # the concept was found, only the name is wrong


# def test_dropped_easy_field_lowers_recall_not_name_accuracy():
#     backend = copy.deepcopy(load_real())
#     backend["data"]["proposed_schema"]["fields"] = [
#         x for x in backend["data"]["proposed_schema"]["fields"] if x["name"] != "salary"
#     ]
#     ca = post_evaluate(client, backend).json()["schema_metrics"]["category_accuracy"]
#     assert ca["easy"]["concept_recall"] == pytest.approx(3 / 4)
#     assert ca["easy"]["name_accuracy"] == 1.0
#     assert ca["synonym"]["concept_recall"] == 1.0


# def test_schema_category_totals_agree_with_overall():
#     sm = post_evaluate(client, load_real()).json()["schema_metrics"]
#     ca = sm["category_accuracy"]
#     correct = sum(c["correct"] for c in ca.values())
#     total = sum(c["total"] for c in ca.values())
#     assert correct / total == pytest.approx(sm["proposal_accuracy"]["name_accuracy"])


def test_real_response_has_no_warnings():
    assert post_evaluate(client, load_real()).json()["warnings"] == []

def test_real_response_reaches_excellent():
    sc = post_evaluate(client, load_real()).json()["success_criteria"]
    assert sc["highest_tier"] == "excellent"
    assert all(t["status"] == "met" for t in sc["tiers"])


def test_single_error_on_seven_columns_misses_every_tier():
    # 6/7 = 85.7%: accuracy and coverage are fine, but high-confidence accuracy
    # (also 85.7%) is under the 90% minimum
    backend = copy.deepcopy(load_real())
    set_target(backend, "Role", "occupation")
    sc = post_evaluate(client, backend).json()["success_criteria"]
    assert sc["highest_tier"] is None
    minimum = sc["tiers"][0]
    failed = [c["metric"] for c in minimum["criteria"] if c["status"] == "failed"]
    assert failed == ["high_confidence_accuracy"]
    assert minimum["criteria"][0]["based_on"] == 7