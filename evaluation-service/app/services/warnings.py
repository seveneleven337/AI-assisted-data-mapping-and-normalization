import unicodedata

from app.config import SOURCE_OVERLAP_THRESHOLD
from app.models.evaluation import EvaluationWarning, Mapping

MAX_PAIRS = 5


def _norm(value: str) -> str:
    return unicodedata.normalize("NFC", value).strip().casefold()


def build_warnings(mappings: list[Mapping], truth: dict[str, set[str]]) -> list[EvaluationWarning]:
    if not mappings:
        return [EvaluationWarning(
            code="no_mappings",
            message="The backend response contains no mappings, so nothing could be scored.",
        )]

    mapped = list(dict.fromkeys(m.source for m in mappings))      # unique, in order
    unknown = [s for s in mapped if s not in truth]
    matched = len(mapped) - len(unknown)
    warnings: list[EvaluationWarning] = []

    if matched == 0:
        warnings.append(EvaluationWarning(
            code="no_matching_sources",
            message=(f"None of the {len(mapped)} mapped source columns exist in the ground truth, "
                     "so accuracy and coverage are 0. The response and the ground truth probably "
                     "belong to different benchmark files."),
        ))
    elif truth:
        share_mapped = matched / len(mapped)
        share_truth = matched / len(truth)
        if share_mapped < SOURCE_OVERLAP_THRESHOLD or share_truth < SOURCE_OVERLAP_THRESHOLD:
            warnings.append(EvaluationWarning(
                code="low_source_overlap",
                message=(f"Only {matched} of {len(mapped)} mapped sources exist in the ground truth, "
                         f"and only {matched} of {len(truth)} ground truth sources were mapped. "
                         "Check that both files belong to the same benchmark."),
            ))

    by_norm = {_norm(s): s for s in truth}
    pairs = [(s, by_norm[_norm(s)]) for s in unknown if _norm(s) in by_norm]
    if pairs:
        shown = ", ".join(f"'{a}' vs '{b}'" for a, b in pairs[:MAX_PAIRS])
        more = f" (and {len(pairs) - MAX_PAIRS} more)" if len(pairs) > MAX_PAIRS else ""
        warnings.append(EvaluationWarning(
            code="source_name_differs",
            message=(f"Mapped sources differ from ground truth only in case, spacing or Unicode form: "
                     f"{shown}{more}. Source matching is exact, so these count as wrong."),
        ))
    return warnings