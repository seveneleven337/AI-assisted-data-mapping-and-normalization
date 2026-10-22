from app.config import CONFIDENCE_THRESHOLD
from app.models.evaluation import Mapping, MappingResult
from app.services.common import is_correct


def build_mapping_results(
    mappings: list[Mapping],
    truth: dict[str, set[str]],
    categories: dict[str, str],
) -> list[MappingResult]:
    return [
        MappingResult(
            source=m.source,
            target=m.target,
            expected=sorted(truth[m.source]) if m.source in truth else None,
            correct=is_correct(m, truth),
            confidence=m.confidence,
            needs_review=m.confidence < CONFIDENCE_THRESHOLD,
            difficulty_category=categories.get(m.source),
            reason=m.reason,
        )
        for m in mappings
    ]