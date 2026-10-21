from app.models.evaluation import GroundTruthItem, Mapping

def build_truth(items):
    return {i.source_field: set(i.ground_truth_schema_field.split("|")) for i in items}

def is_correct(mapping, truth):
    return mapping.target in truth.get(mapping.source, set())