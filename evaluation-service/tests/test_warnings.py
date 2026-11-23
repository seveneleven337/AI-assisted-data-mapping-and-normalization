from app.services.warnings import build_warnings
from tests.helpers import TRUTH, m


def codes(mappings, truth=TRUTH):
    return [w.code for w in build_warnings(mappings, truth)]


def test_matching_files_give_no_warnings():
    ms = [m("emp_no", "employee_id"), m("mail_address", "email"), m("monthly_pay", "salary")]
    assert codes(ms) == []


def test_wrong_target_is_not_a_warning():
    # Wrong answers are scored, not warned about
    assert codes([m("emp_no", "wrong"), m("mail_address", "email")]) == []


def test_no_mappings():
    assert codes([]) == ["no_mappings"]


def test_no_matching_sources():
    ws = build_warnings([m("x", "a"), m("y", "b")], TRUTH)
    assert [w.code for w in ws] == ["no_matching_sources"]
    assert "2 mapped source columns" in ws[0].message


def test_low_overlap_when_most_mapped_sources_are_unknown():
    ms = [m("emp_no", "employee_id"), m("x", "a"), m("y", "b")]
    assert codes(ms) == ["low_source_overlap"]


def test_low_overlap_when_most_ground_truth_sources_are_unmapped():
    assert codes([m("emp_no", "employee_id")]) == ["low_source_overlap"]


def test_overlap_threshold_is_not_inclusive():
    truth = {"a": {"x"}, "b": {"y"}}
    assert codes([m("a", "x"), m("c", "z")], truth) == []       # exactly 50% on both sides


def test_name_differences_are_named():
    ms = [m("EMP_NO", "employee_id"), m("mail_address", "email"), m("monthly_pay", "salary")]
    ws = build_warnings(ms, TRUTH)
    assert [w.code for w in ws] == ["source_name_differs"]
    assert "'EMP_NO' vs 'emp_no'" in ws[0].message


def test_unicode_and_spacing_differences_are_detected():
    truth = {"Département": {"department"}}
    nfd = "De\u0301partement ".replace("partement", "partement")   # decomposed é + trailing space
    ws = build_warnings([m(nfd, "department")], truth)
    assert "source_name_differs" in [w.code for w in ws]


def test_mismatched_and_near_match_warnings_can_combine():
    assert codes([m("EMP_NO", "employee_id")]) == ["no_matching_sources", "source_name_differs"]


def test_duplicate_sources_are_counted_once():
    ms = [m("emp_no", "a"), m("emp_no", "b"), m("mail_address", "email"), m("monthly_pay", "salary")]
    assert codes(ms) == []