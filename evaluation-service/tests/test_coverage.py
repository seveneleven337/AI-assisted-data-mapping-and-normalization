from app.services.coverage import calculate_coverage
from tests.helpers import TRUTH, m


def test_full_coverage():
    ms = [m("emp_no", "employee_id"), m("mail_address", "email"), m("monthly_pay", "salary")]
    assert calculate_coverage(ms, TRUTH) == 1.0


def test_partial_coverage():
    assert calculate_coverage([m("emp_no", "employee_id")], TRUTH) == 1 / 3


def test_wrong_target_still_counts_as_covered():
    assert calculate_coverage([m("emp_no", "wrong")], TRUTH) == 1 / 3


def test_unknown_source_does_not_inflate_coverage():
    assert calculate_coverage([m("not_in_truth", "x")], TRUTH) == 0.0


def test_duplicate_source_counted_once():
    ms = [m("emp_no", "employee_id"), m("emp_no", "employee_id")]
    assert calculate_coverage(ms, TRUTH) == 1 / 3


def test_empty_truth_returns_none():
    assert calculate_coverage([m("emp_no", "employee_id")], {}) is None