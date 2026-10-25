from app.services.category_accuracy import calculate_category_accuracy
from tests.helpers import CATEGORIES, TRUTH, m


def run(*mappings):
    return calculate_category_accuracy(list(mappings), TRUTH, CATEGORIES)


def test_per_category_split():
    r = run(m("emp_no", "employee_id"), m("mail_address", "wrong"), m("monthly_pay", "salary"))
    assert (r["easy"].correct, r["easy"].total, r["easy"].accuracy) == (1, 2, 0.5)
    assert (r["synonym"].correct, r["synonym"].total, r["synonym"].accuracy) == (1, 1, 1.0)


def test_category_with_no_mappings_is_null_not_zero():
    r = run(m("emp_no", "employee_id"))
    assert r["synonym"].accuracy is None
    assert r["synonym"].total == 0


def test_all_categories_present_even_with_no_mappings():
    r = run()
    assert list(r) == ["easy", "synonym"]
    assert all(v.accuracy is None for v in r.values())


def test_unknown_source_is_excluded():
    r = run(m("not_in_truth", "employee_id"))
    assert r["easy"].total == 0 and r["synonym"].total == 0


def test_wrong_confident_mapping_counts_wrong():
    r = run(m("monthly_pay", "wrong", 0.99))
    assert r["synonym"].accuracy == 0.0


def test_duplicate_source_counts_twice():
    # Same behaviour as mapping_accuracy
    r = run(m("emp_no", "employee_id"), m("emp_no", "employee_id"))
    assert r["easy"].total == 2