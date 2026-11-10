# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# from app.services.schema_category_accuracy import calculate_schema_category_accuracy
# from app.services.schema_proposal_accuracy import calculate_schema_proposal_accuracy
# from tests.helpers import CATEGORIES, TRUTH, f, schema


# def run(*fields):
#     results = calculate_schema_proposal_accuracy(schema(*fields), TRUTH).field_results
#     return calculate_schema_category_accuracy(results, CATEGORIES)


# def test_per_category_split():
#     r = run(f("employee_id", "emp_no"), f("wrong", "mail_address"), f("salary", "monthly_pay"))
#     assert (r["easy"].correct, r["easy"].total, r["easy"].name_accuracy) == (1, 2, 0.5)
#     assert (r["synonym"].correct, r["synonym"].total, r["synonym"].name_accuracy) == (1, 1, 1.0)


# def test_concept_recall_per_category():
#     r = run(f("employee_id", "emp_no"))
#     assert (r["easy"].covered, r["easy"].concept_total, r["easy"].concept_recall) == (1, 2, 0.5)
#     assert (r["synonym"].covered, r["synonym"].concept_recall) == (0, 0.0)


# def test_category_with_no_fields_is_null_not_zero():
#     r = run(f("employee_id", "emp_no"))
#     assert r["synonym"].name_accuracy is None
#     assert r["synonym"].total == 0


# def test_all_categories_present_for_empty_schema():
#     r = run()
#     assert list(r) == ["easy", "synonym"]
#     assert all(v.name_accuracy is None and v.concept_recall == 0.0 for v in r.values())


# def test_invented_field_is_excluded():
#     r = run(f("employee_id", "emp_no"), f("bonus", "not_in_truth"), f("ghost"))
#     assert sum(v.total for v in r.values()) == 1


# def test_mixed_category_field_goes_to_its_own_bucket():
#     r = run(f("employee_id", "emp_no", "monthly_pay"))
#     assert r["mixed"].total == 1 and r["mixed"].correct == 0
#     assert r["easy"].total == 0 and r["synonym"].total == 0
#     # both sources still count as covered concepts
#     assert r["easy"].covered == 1 and r["synonym"].covered == 1


# def test_wrong_name_in_synonym_category_is_isolated():
#     r = run(f("employee_id", "emp_no"), f("email", "mail_address"), f("wrong", "monthly_pay"))
#     assert r["easy"].name_accuracy == 1.0
#     assert r["synonym"].name_accuracy == 0.0