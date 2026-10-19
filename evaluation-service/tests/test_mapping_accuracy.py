from app.services.mapping_accuracy import calculate_mapping_accuracy
from tests.helpers import TRUTH, m


def test_all_correct():
    ms = [m("emp_no", "employee_id"), m("mail_address", "email")]
    assert calculate_mapping_accuracy(ms, TRUTH) == 1.0


def test_one_of_three_wrong():
    ms = [m("emp_no", "employee_id"), m("mail_address", "wrong"), m("monthly_pay", "salary")]
    assert calculate_mapping_accuracy(ms, TRUTH) == 2 / 3


def test_unknown_source_counts_as_wrong():
    assert calculate_mapping_accuracy([m("not_in_truth", "employee_id")], TRUTH) == 0.0


def test_empty_returns_none():
    assert calculate_mapping_accuracy([], TRUTH) is None