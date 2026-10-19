from app.config import CONFIDENCE_THRESHOLD
from app.models.evaluation import Mapping
from app.services.common import is_correct

def calculate_high_confidence_accuracy(mappings: list[Mapping], truth: dict[str, str]) -> float | None:
    high = [m for m in mappings if m.confidence >= CONFIDENCE_THRESHOLD]
    if not high:
        return None  # undefined, not 0
    return sum(is_correct(m, truth) for m in high) / len(high)