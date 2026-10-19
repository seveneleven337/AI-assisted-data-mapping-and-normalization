from app.config import CONFIDENCE_THRESHOLD
from app.models.evaluation import Mapping

def calculate_review_rate(mappings: list[Mapping]) -> float | None:
    if not mappings:
        return None
    return sum(m.confidence < CONFIDENCE_THRESHOLD for m in mappings) / len(mappings)