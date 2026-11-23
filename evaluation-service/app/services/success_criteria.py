from app.config import CONFIDENCE_THRESHOLD, SUCCESS_TIERS
from app.models.evaluation import (
    CriterionResult, Mapping, MappingMetrics, SuccessCriteria, TierResult,
)

TOLERANCE = 1e-9


def _passes(actual: float, operator: str, threshold: float) -> bool:
    if operator == ">=":
        return actual >= threshold - TOLERANCE
    if operator == "<=":
        return actual <= threshold + TOLERANCE
    raise ValueError(f"unknown operator {operator!r}")


def _sample_sizes(mappings: list[Mapping], truth: dict) -> dict[str, int]:
    return {
        "mapping_accuracy": len(mappings),
        "coverage": len(truth),
        "high_confidence_accuracy": sum(m.confidence >= CONFIDENCE_THRESHOLD for m in mappings),
        "human_review_rate": len(mappings),
    }


def evaluate_tiers(values: dict, sizes: dict, tiers: list[dict]) -> SuccessCriteria:
    results: list[TierResult] = []
    highest = None

    for tier in tiers:
        criteria = []
        for metric, (operator, threshold) in tier["criteria"].items():
            actual = values.get(metric)
            if actual is None:
                status = "not_evaluated"
            else:
                status = "passed" if _passes(actual, operator, threshold) else "failed"
            criteria.append(CriterionResult(
                metric=metric, operator=operator, threshold=threshold,
                actual=actual, based_on=sizes.get(metric, 0), status=status,
            ))

        statuses = [c.status for c in criteria]
        if "failed" in statuses:
            tier_status = "not_met"
        elif "not_evaluated" in statuses:
            tier_status = "not_evaluated"
        else:
            tier_status = "met"
            highest = tier["name"]       # tiers are ordered, so the last met one wins

        results.append(TierResult(
            name=tier["name"], description=tier["description"], status=tier_status,
            passed=statuses.count("passed"), total=len(criteria), criteria=criteria,
        ))

    return SuccessCriteria(highest_tier=highest, tiers=results)


def evaluate_success_criteria(
    metrics: MappingMetrics,
    mappings: list[Mapping],
    truth: dict,
    tiers: list[dict] = SUCCESS_TIERS,
) -> SuccessCriteria:
    values = {name: getattr(metrics, name) for name in MappingMetrics.model_fields}
    return evaluate_tiers(values, _sample_sizes(mappings, truth), tiers)