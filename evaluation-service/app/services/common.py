from app.models.evaluation import GroundTruthItem

def build_truth(items):
    return {i.source_field: set(i.ground_truth_schema_field.split("|")) for i in items}

def build_categories(items: list[GroundTruthItem]) -> dict[str, str]:
    return {i.source_field: i.difficulty_category for i in items}

def is_correct(mapping, truth):
    return mapping.target in truth.get(mapping.source, set())