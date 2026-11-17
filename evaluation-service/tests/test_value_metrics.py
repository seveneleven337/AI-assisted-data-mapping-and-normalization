import pytest

from app.models.evaluation import BackendData
from app.services.common import build_truth
from app.services.ground_truth_file import parse_ground_truth_file
from app.services.value_metrics import build_value_metrics

GT = (
    "source,ID,Name,State,Notes\n"
    "accepted_names,employee_id,full_name,status,remarks\n"
    "category,easy,easy,easy,easy\n"
    "format,integer,proper_case,closed:Active|On Leave|Terminated,none\n"
    "value,1000,Matti Meikäläinen,Active,x\n"
)
MAPPINGS = [
    {"source": "ID", "target": "employee_id", "confidence": 0.98},
    {"source": "Name", "target": "full_name", "confidence": 0.98},
    {"source": "State", "target": "status", "confidence": 0.98},
]


def run(rows, mappings=MAPPINGS, gt_text=GT, columns=None, **extra):
    gt = parse_ground_truth_file(gt_text.encode())
    normalized = {"rows": rows}
    if columns is not None:
        normalized["columns"] = columns
    data = BackendData.model_validate(
        {"model": "m", "mappings": mappings, "normalized": normalized, **extra})
    return build_value_metrics(data, gt, build_truth(gt.items))


def col(result, source):
    return next(c for c in result.per_column if c.source == source)


def row(i, n, s):
    return {"employee_id": i, "full_name": n, "status": s}


def test_all_conforming():
    r = run([row("1000", "Anna Virtanen", "Active"), row("1001", "M. Koskinen", "On Leave")])
    assert r.mean_column_conformance == 1.0 and r.fully_conformant_rows == 1.0
    assert r.columns_evaluated == 3 and r.columns_unprofiled == ["Notes"] and r.extra_columns == []


def test_mixed_errors():
    r = run([row("EMP-1000", "anna virtanen", "Working"),
             row("1001", "Anna Virtanen", "On Leave"),
             row("1002", "Anna Virtanen", "active")])
    assert col(r, "ID").conformance == pytest.approx(2 / 3)
    assert col(r, "ID").error_types == {"not_integer": 1}
    assert col(r, "Name").error_types == {"casing": 1}
    assert col(r, "State").conformance == pytest.approx(1 / 3)
    assert col(r, "State").error_types == {"not_in_set": 1, "casing": 1}
    assert r.mean_column_conformance == pytest.approx(5 / 9)
    assert (r.fully_conformant_rows, r.fully_conformant_row_count) == (pytest.approx(1 / 3), 1)
    assert (col(r, "ID").examples[0].row, col(r, "ID").examples[0].value) == (1, "EMP-1000")
    assert r.weakest_column_conformance == pytest.approx(1 / 3)      # State


def test_wrong_mapping_is_flagged_but_still_checked():
    wrong = [*MAPPINGS[:2], {"source": "State", "target": "employee_id", "confidence": 0.98}]
    c = col(run([row("1000", "Anna Virtanen", "Active")], wrong), "State")
    assert c.mapping_correct is False and c.target == "employee_id"
    assert c.error_types == {"not_in_set": 1}


def test_unmapped_source():
    r = run([row("1000", "Anna Virtanen", "Active")], MAPPINGS[:2])
    assert col(r, "State").status == "not_mapped" and col(r, "State").conformance is None
    assert r.columns_evaluated == 2 and r.mean_column_conformance == 1.0


def test_missing_normalized_column():
    r = run([{"employee_id": "1000", "full_name": "Anna Virtanen"}])
    assert col(r, "State").status == "column_missing"


def test_extra_column_is_listed_not_scored():
    r = run([{**row("1000", "Anna Virtanen", "Active"), "salary_currency": "EUR"}])
    assert r.extra_columns == ["salary_currency"]


def test_numbers_and_nulls():
    r = run([row(1000, "Anna Virtanen", None)])
    assert col(r, "ID").conformance == 1.0
    assert col(r, "State").error_types == {"empty": 1}


def test_examples_are_limited_but_counts_are_complete():
    c = col(run([row("x", "Anna Virtanen", "Active")] * 8), "ID")
    assert len(c.examples) == 5 and c.error_types == {"not_integer": 8}


def test_incomplete_rows_note():
    r = run([row("1000", "Anna Virtanen", "Active")], summary={"rows": 100})
    assert (r.rows_evaluated, r.rows_expected) == (1, 100)
    assert [n.code for n in r.notes] == ["rows_incomplete"]


def test_empty_rows_have_no_overall_score():
    r = run([], columns=["employee_id", "full_name", "status"])
    assert col(r, "ID").status == "no_rows" and r.mean_column_conformance is None


def test_none_without_normalized_or_without_format_row():
    gt = parse_ground_truth_file(GT.encode())
    data = BackendData.model_validate({"model": "m", "mappings": MAPPINGS})
    assert build_value_metrics(data, gt, build_truth(gt.items)) is None
    assert run([row("1", "A", "Active")], gt_text=GT.replace("format,integer,proper_case,closed:Active|On Leave|Terminated,none\n", "")) is None