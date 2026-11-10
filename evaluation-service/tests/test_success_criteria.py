import pytest

from app.models.evaluation import MappingMetrics
from app.services.success_criteria import evaluate_success_criteria
from tests.helpers import TRUTH, m


def run(accuracy, coverage, hca, review, mappings=(), tiers=None):
    metrics = MappingMetrics(
        mapping_accuracy=accuracy, coverage=coverage,
        high_confidence_accuracy=hca, human_review_rate=review,
    )
    kwargs = {"tiers": tiers} if tiers else {}
    return evaluate_success_criteria(metrics, list(mappings), TRUTH, **kwargs)


def status(result, tier):
    return next(t for t in result.tiers if t.name == tier).status


def test_tiers_are_ordered_least_to_most_strict():
    assert [t.name for t in run(1, 1, 1, 0).tiers] == ["minimum", "target", "excellent"]


def test_excellent_exactly_on_every_threshold():
    r = run(0.90, 0.95, 0.98, 0.10)
    assert r.highest_tier == "excellent"
    assert [t.status for t in r.tiers] == ["met", "met", "met"]


def test_target_when_one_metric_misses_excellent():
    r = run(0.899, 0.95, 0.98, 0.10)                  # accuracy just under 90%
    assert r.highest_tier == "target"
    assert status(r, "excellent") == "not_met"


def test_minimum_only():
    assert run(0.80, 0.85, 0.90, 0.30).highest_tier == "minimum"


def test_no_tier_reached():
    r = run(0.70, 1.0, 1.0, 0.0)
    assert r.highest_tier is None
    assert [t.status for t in r.tiers] == ["not_met"] * 3


def test_one_failing_criterion_blocks_the_whole_tier():
    r = run(1.0, 0.90, 1.0, 0.0)                      # coverage 90% passes target, fails excellent
    assert r.highest_tier == "target"
    excellent = next(t for t in r.tiers if t.name == "excellent")
    assert (excellent.passed, excellent.total) == (3, 4)


def test_review_rate_is_a_ceiling():
    assert status(run(1, 1, 1, 0.31), "minimum") == "not_met"
    assert status(run(1, 1, 1, 0.30), "minimum") == "met"


def test_float_noise_does_not_fail_a_boundary():
    assert status(run(1, 1, 1, 0.1 + 0.2), "minimum") == "met"   # 0.30000000000000004


def test_null_metric_is_not_evaluated_not_failed():
    r = run(1.0, 1.0, None, 0.0)
    assert r.highest_tier is None
    assert [t.status for t in r.tiers] == ["not_evaluated"] * 3
    crit = next(c for c in r.tiers[0].criteria if c.metric == "high_confidence_accuracy")
    assert crit.status == "not_evaluated" and crit.actual is None


def test_failed_beats_not_evaluated():
    assert status(run(0.5, 1.0, None, 0.0), "minimum") == "not_met"


def test_based_on_counts():
    ms = [m("emp_no", "employee_id", 0.98), m("mail_address", "email", 0.99), m("monthly_pay", "salary", 0.90)]
    r = run(1, 1, 1, 0.33, mappings=ms)
    based = {c.metric: c.based_on for c in r.tiers[0].criteria}
    assert based == {
        "mapping_accuracy": 3, "coverage": 3,              # 3 mappings, 3 ground truth sources
        "high_confidence_accuracy": 2, "human_review_rate": 3,
    }


def test_thresholds_come_from_the_tier_definition():
    custom = [{"name": "strict", "description": "d", "criteria": {"mapping_accuracy": (">=", 0.99)}}]
    assert run(0.98, 1, 1, 0, tiers=custom).highest_tier is None
    assert run(0.99, 1, 1, 0, tiers=custom).highest_tier == "strict"


def test_criteria_report_threshold_and_operator():
    c = run(1, 1, 1, 0).tiers[2].criteria
    assert [(x.metric, x.operator, x.threshold) for x in c] == [
        ("mapping_accuracy", ">=", 0.90), ("coverage", ">=", 0.95),
        ("high_confidence_accuracy", ">=", 0.98), ("human_review_rate", "<=", 0.10),
    ]