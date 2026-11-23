from app.models.evaluation import BackendData, ProcessingMetrics, TokenUsage


def _div(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or not denominator:        # None or 0
        return None
    return round(numerator / denominator, 3)


def build_processing(data: BackendData) -> ProcessingMetrics | None:
    """Operational metrics from the backend's own measurements. None if it sent neither time nor tokens."""
    if data.time is None and data.tokens is None:
        return None

    mapping_count = len(data.mappings)
    rows = data.summary.rows if data.summary else None

    pre = ai = post = None
    if data.time:
        pre, ai, post = data.time.preprocessing_ms, data.time.gemini_ms, data.time.postprocessing_ms
    parts = (pre, ai, post)
    total = round(sum(parts), 3) if all(p is not None for p in parts) else None

    tokens = None
    if data.tokens:
        t = data.tokens
        tokens = TokenUsage(
            prompt=t.prompt, response=t.response, thinking=t.thinking, total=t.total,
            per_mapping=_div(t.total, mapping_count),
        )

    return ProcessingMetrics(
        mapping_count=mapping_count,
        rows=rows,
        preprocessing_ms=pre,
        ai_ms=ai,
        postprocessing_ms=post,
        total_ms=total,
        ai_share=_div(ai, total),
        per_mapping_ms=_div(total, mapping_count),
        ai_per_mapping_ms=_div(ai, mapping_count),
        per_row_ms=_div(total, rows),
        tokens=tokens,
    )