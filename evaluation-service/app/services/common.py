from app.models.evaluation import GroundTruthItem, Mapping

def build_truth(items: list[GroundTruthItem]) -> dict[str, str]:
    return {i.source_field: i.ground_truth_schema_field for i in items}

def is_correct(mapping: Mapping, truth: dict[str, str]) -> bool:
    return truth.get(mapping.source) == mapping.target