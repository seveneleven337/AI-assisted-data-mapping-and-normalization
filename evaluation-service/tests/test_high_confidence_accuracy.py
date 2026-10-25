from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from tests.helpers import TRUTH, m


def test_ignores_low_confidence_mappings():
    ms = [m("emp_no", "employee_id", 0.98), m("mail_address", "wrong", 0.80)]
    assert calculate_high_confidence_accuracy(ms, TRUTH) == 1.0


def test_confident_but_wrong():
    ms = [m("emp_no", "employee_id", 0.98), m("mail_address", "wrong", 0.99)]
    assert calculate_high_confidence_accuracy(ms, TRUTH) == 0.5


def test_boundary_095_is_included():
    assert calculate_high_confidence_accuracy([m("emp_no", "employee_id", 0.95)], TRUTH) == 1.0


def test_no_high_confidence_returns_none():
    assert calculate_high_confidence_accuracy([m("emp_no", "employee_id", 0.90)], TRUTH) is None