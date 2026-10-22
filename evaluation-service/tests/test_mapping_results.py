from app.services.mapping_results import build_mapping_results
from tests.helpers import TRUTH, m

CATEGORIES = {"emp_no": "easy", "mail_address": "easy", "monthly_pay": "synonym"}


def run(*mappings):
    return build_mapping_results(list(mappings), TRUTH, CATEGORIES)


def test_correct_mapping():
    r = run(m("emp_no", "employee_id", 0.98))[0]
    assert r.correct is True
    assert r.expected == ["employee_id"]
    assert r.difficulty_category == "easy"
    assert r.needs_review is False


def test_wrong_mapping_shows_expected_name():
    r = run(m("mail_address", "wrong", 0.99))[0]
    assert r.correct is False
    assert r.target == "wrong"
    assert r.expected == ["email"]


def test_unknown_source():
    r = run(m("not_in_truth", "x", 0.9))[0]
    assert r.correct is False
    assert r.expected is None
    assert r.difficulty_category is None


def test_review_boundary():
    assert run(m("emp_no", "employee_id", 0.95))[0].needs_review is False
    assert run(m("emp_no", "employee_id", 0.94))[0].needs_review is True


def test_order_is_preserved():
    rs = run(m("monthly_pay", "salary"), m("emp_no", "employee_id"))
    assert [r.source for r in rs] == ["monthly_pay", "emp_no"]


def test_empty_list():
    assert run() == []