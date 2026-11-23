from app.models.evaluation import ColumnConformance, ValueMetrics
from app.services.value_success_criteria import evaluate_value_success_criteria


def vm(mean, rows, weakest, evaluated=7, profiled=7):
    return ValueMetrics(
        rows_evaluated=100, rows_expected=100, columns_evaluated=evaluated,
        columns_unprofiled=[], extra_columns=[],
        mean_column_conformance=mean, weakest_column_conformance=weakest,
        fully_conformant_rows=rows, fully_conformant_row_count=0,
        per_column=[ColumnConformance(source=f"c{i}", format="integer", status="evaluated")
                    for i in range(profiled)],
        notes=[],
    )


def status(result, tier):
    return next(t for t in result.tiers if t.name == tier).status


def test_nothing_evaluated_fails_on_coverage_and_leaves_the_rest_unknown():
    # 7 columns have a format rule, but none could be evaluated (for example none were mapped)
    r = evaluate_value_success_criteria(vm(None, None, None, evaluated=0, profiled=7))
    assert r.highest_tier is None
    assert status(r, "minimum") == "not_met"
    by_metric = {c.metric: c.status for c in r.tiers[0].criteria}
    assert by_metric == {
        "mean_column_conformance": "not_evaluated",
        "fully_conformant_rows": "not_evaluated",
        "weakest_column_conformance": "not_evaluated",
        "profiled_column_coverage": "failed",
    }


def test_no_profiled_columns_is_not_evaluated():
    # No format rules at all: coverage is 0/0, so every criterion is unknown
    r = evaluate_value_success_criteria(vm(None, None, None, evaluated=0, profiled=0))
    assert r.highest_tier is None
    assert all(t.status == "not_evaluated" for t in r.tiers)