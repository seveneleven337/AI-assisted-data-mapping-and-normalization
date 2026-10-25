from app.models.evaluation import Mapping
from app.services.common import is_correct

def calculate_mapping_accuracy(mappings: list[Mapping], truth: dict[str, str]) -> float | None:
    if not mappings:
        return None
    return sum(is_correct(m, truth) for m in mappings) / len(mappings)