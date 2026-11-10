# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# import pytest

# from app.services.schema_consistency import calculate_schema_consistency
# from tests.helpers import f, m, schema

# MAPPINGS = [m("emp_no", "employee_id"), m("mail_address", "email"), m("monthly_pay", "salary")]
# GOOD = [f("employee_id", "emp_no"), f("email", "mail_address"), f("salary", "monthly_pay")]


# def run(fields, mappings=MAPPINGS):
#     return calculate_schema_consistency(mappings, schema(*fields))


# def types(r):
#     return [i.type for i in r.issues]


# def test_consistent_schema():
#     r = run(GOOD)
#     assert r.score == 1.0 and r.is_consistent and r.issues == []


# def test_mapping_to_unknown_field():
#     ms = [m("emp_no", "ghost"), *MAPPINGS[1:]]
#     r = run(GOOD, ms)
#     assert set(types(r)) == {"unknown_target", "unused_field", "source_not_mapped"}
#     assert r.score == pytest.approx(4 / 6)


# def test_source_missing_from_field_sources():
#     r = run([f("employee_id"), *GOOD[1:]])
#     assert types(r) == ["source_not_listed"]
#     assert r.score == pytest.approx(5 / 6)


# def test_unused_field():
#     r = run([*GOOD, f("bonus")])
#     assert types(r) == ["unused_field"]
#     assert r.score == pytest.approx(6 / 7)


# def test_listed_source_is_not_mapped_to_the_field():
#     r = run([f("employee_id", "emp_no", "monthly_pay"), *GOOD[1:]])
#     assert types(r) == ["source_not_mapped"]
#     assert r.score == pytest.approx(5 / 6)


# def test_duplicate_field_names():
#     fields = [f("employee_id", "emp_no"), f("email", "mail_address"), f("email", "monthly_pay")]
#     ms = [MAPPINGS[0], MAPPINGS[1], m("monthly_pay", "email")]
#     r = run(fields, ms)
#     assert types(r) == ["duplicate_field_name"]
#     assert r.score == pytest.approx(4 / 6)


# def test_nothing_to_check():
#     r = run([], [])
#     assert r.score is None and r.is_consistent is True