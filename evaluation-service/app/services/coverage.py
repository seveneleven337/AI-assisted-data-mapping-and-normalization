from app.models.evaluation import Mapping

def calculate_coverage(mappings: list[Mapping], truth: dict[str, str]) -> float | None:
    if not truth:
        return None
    mapped = {m.source for m in mappings} & set(truth)
    return len(mapped) / len(truth)