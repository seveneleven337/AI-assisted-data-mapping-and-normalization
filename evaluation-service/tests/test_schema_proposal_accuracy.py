# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

# import pytest

# from app.services.schema_proposal_accuracy import calculate_schema_proposal_accuracy
# from tests.helpers import TRUTH, f, schema

# GOOD = [f("employee_id", "emp_no"), f("email", "mail_address"), f("salary", "monthly_pay")]


# def run(*fields, truth=TRUTH):
#     return calculate_schema_proposal_accuracy(schema(*fields), truth)


# def test_perfect_schema():
#     r = run(*GOOD)
#     assert (r.name_accuracy, r.concept_recall, r.concept_precision) == (1.0, 1.0, 1.0)
#     assert r.missed_concepts == [] and r.extra_fields == []


# def test_wrong_name_lowers_name_accuracy_only():
#     r = run(f("employee_id", "emp_no"), f("wrong", "mail_address"), f("salary", "monthly_pay"))
#     assert r.name_accuracy == pytest.approx(2 / 3)
#     assert r.concept_recall == 1.0 and r.concept_precision == 1.0
#     assert r.field_results[1].expected == ["email"]


# def test_missed_concept_lowers_recall_only():
#     r = run(f("employee_id", "emp_no"), f("email", "mail_address"))
#     assert r.concept_recall == pytest.approx(2 / 3)
#     assert r.name_accuracy == 1.0 and r.concept_precision == 1.0
#     assert r.missed_concepts == ["monthly_pay"]


# def test_invented_field_lowers_precision():
#     r = run(*GOOD, f("bonus", "not_in_truth"))
#     assert r.concept_precision == pytest.approx(3 / 4)
#     assert r.name_accuracy == pytest.approx(3 / 4)
#     assert r.concept_recall == 1.0
#     assert r.extra_fields == ["bonus"]


# def test_field_without_sources_is_extra():
#     r = run(*GOOD, f("ghost"))
#     assert r.extra_fields == ["ghost"]
#     assert r.field_results[-1].expected is None


# def test_synonym_is_accepted():
#     truth = {"Role": {"role", "job_title"}}
#     assert run(f("job_title", "Role"), truth=truth).name_accuracy == 1.0


# def test_multi_source_field_needs_a_name_accepted_for_every_source():
#     # emp_no and mail_address share no accepted names, so no name can be correct
#     r = run(f("employee_id", "emp_no", "mail_address"))
#     assert r.field_results[0].known_concept is True
#     assert r.field_results[0].correct is False


# def test_empty_schema():
#     r = run()
#     assert r.name_accuracy is None and r.concept_precision is None
#     assert r.concept_recall == 0.0
#     assert r.missed_concepts == ["emp_no", "mail_address", "monthly_pay"]