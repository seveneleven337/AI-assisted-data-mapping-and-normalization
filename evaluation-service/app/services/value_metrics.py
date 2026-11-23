from collections import Counter

from app.models.evaluation import (
    BackendData, ColumnConformance, EvaluationWarning, FormatExample, ValueMetrics,
)
from app.models.ground_truth import GroundTruthFile
from app.services.common import is_correct
from app.services.format_rules import check_value, parse_format_rule

MAX_EXAMPLES = 5
MAX_VALUE_CHARS = 100


def build_value_metrics(data: BackendData, ground_truth: GroundTruthFile, truth: dict) -> ValueMetrics | None:
    """Format conformance of the normalized values. None without normalized rows or format rules."""
    normalized = data.normalized
    if normalized is None or not ground_truth.formats:
        return None

    rows = normalized.rows
    column_list = normalized.columns or (list(rows[0]) if rows else [])
    columns = set(column_list)
    canonical = dict(zip((i.source_field for i in ground_truth.items), ground_truth.columns))
    by_source: dict = {}
    for m in data.mappings:
        by_source.setdefault(m.source, m)

    results: list[ColumnConformance] = []
    unprofiled: list[str] = []
    row_ok = [True] * len(rows)

    for item in ground_truth.items:
        spec = ground_truth.formats.get(item.source_field)
        if spec is None:
            unprofiled.append(item.source_field)
            continue

        base = {"source": item.source_field, "format": spec,
                "difficulty_category": item.difficulty_category}
        mapping = by_source.get(item.source_field)
        if mapping is None:
            results.append(ColumnConformance(**base, status="not_mapped"))
            continue
        base.update(target=mapping.target, mapping_correct=is_correct(mapping, truth))
        if mapping.target not in columns:
            results.append(ColumnConformance(**base, status="column_missing"))
            continue
        if not rows:
            results.append(ColumnConformance(**base, status="no_rows"))
            continue

        rule = parse_format_rule(spec, [r.get(canonical[item.source_field], "") for r in ground_truth.rows])
        errors: Counter = Counter()
        examples: list[FormatExample] = []
        conforming = 0
        for i, row in enumerate(rows):
            raw = row.get(mapping.target)
            error = check_value(rule, raw)
            if error is None:
                conforming += 1
                continue
            errors[error] += 1
            row_ok[i] = False
            if len(examples) < MAX_EXAMPLES:
                text = "" if raw is None else str(raw)
                examples.append(FormatExample(row=i + 1, value=text[:MAX_VALUE_CHARS], error=error))
        results.append(ColumnConformance(
            **base, status="evaluated", conformance=conforming / len(rows),
            conforming=conforming, total=len(rows), error_types=dict(errors), examples=examples,
        ))

    evaluated = [c for c in results if c.status == "evaluated"]
    linked = {m.target for m in data.mappings if m.source in truth}
    expected = data.summary.rows if data.summary else None

    notes: list[EvaluationWarning] = []
    if expected is not None and expected != len(rows):
        notes.append(EvaluationWarning(
            code="rows_incomplete",
            message=(f"The response contains {len(rows)} normalized rows but the summary reports "
                     f"{expected}. Conformance describes only the rows received."),
        ))

    return ValueMetrics(
        rows_evaluated=len(rows),
        rows_expected=expected,
        columns_evaluated=len(evaluated),
        columns_unprofiled=unprofiled,
        extra_columns=[c for c in column_list if c not in linked],
        mean_column_conformance=sum(c.conformance for c in evaluated) / len(evaluated) if evaluated else None,
        weakest_column_conformance=min((c.conformance for c in evaluated), default=None),
        fully_conformant_rows=sum(row_ok) / len(rows) if evaluated and rows else None,
        fully_conformant_row_count=sum(row_ok) if evaluated else 0,
        per_column=results,
        notes=notes,
    )