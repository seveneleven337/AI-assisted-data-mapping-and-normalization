from app.services.unmapped_sources import find_unmapped_sources
from tests.helpers import TRUTH, m


def test_all_mapped_returns_empty():
    ms = [m("emp_no", "employee_id"), m("mail_address", "email"), m("monthly_pay", "salary")]
    assert find_unmapped_sources(ms, TRUTH) == []


def test_missing_sources_are_listed_in_truth_order():
    assert find_unmapped_sources([m("mail_address", "email")], TRUTH) == ["emp_no", "monthly_pay"]


def test_no_mappings_returns_all_sources():
    assert find_unmapped_sources([], TRUTH) == ["emp_no", "mail_address", "monthly_pay"]


def test_wrong_target_still_counts_as_mapped():
    # Same rule as coverage: attempted, even if wrong
    assert find_unmapped_sources([m("emp_no", "wrong")], TRUTH) == ["mail_address", "monthly_pay"]


def test_unknown_source_is_ignored():
    assert find_unmapped_sources([m("not_in_truth", "x")], TRUTH) == ["emp_no", "mail_address", "monthly_pay"]