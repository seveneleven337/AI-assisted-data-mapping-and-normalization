from app.config import VALUE_SUCCESS_TIERS
from app.models.evaluation import SuccessCriteria, ValueMetrics
from app.services.success_criteria import evaluate_tiers


def evaluate_value_success_criteria(
    vm: ValueMetrics | None, tiers: list[dict] = VALUE_SUCCESS_TIERS,
) -> SuccessCriteria | None:
    """Tier verdict for the value metrics. None when there are no value metrics."""
    if vm is None:
        return None
    profiled = len(vm.per_column)      # every column that has a format rule
    values = {
        "mean_column_conformance": vm.mean_column_conformance,
        "fully_conformant_rows": vm.fully_conformant_rows,
        "weakest_column_conformance": vm.weakest_column_conformance,
        "profiled_column_coverage": vm.columns_evaluated / profiled if profiled else None,
    }
    sizes = {
        "mean_column_conformance": vm.columns_evaluated,
        "fully_conformant_rows": vm.rows_evaluated,
        "weakest_column_conformance": vm.columns_evaluated,
        "profiled_column_coverage": profiled,
    }
    return evaluate_tiers(values, sizes, tiers)