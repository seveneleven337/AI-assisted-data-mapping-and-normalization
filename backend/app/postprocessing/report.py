"""
Turns a normalization result into a report. `build_report` returns it as a
dictionary for the API response, and `format_report` returns it as plain text
so it can be printed in the terminal.

The API report combines the proposed schema with the mappings: each mapping
(source, target, confidence and reason from the design document) also carries
the dtype and description of its target field. A review status, summary,
warnings and the normalized table are added. Fields that no column maps to are
reported as warnings.

The normalized table holds every row, with the values already normalized by
the backend (see normalizer.py). /normalize turns it into an Excel download.
"""

from typing import Any

from app.core.config import settings
from app.genai.response.models import NormalizationProposal
from app.postprocessing.normalizer import NormalizedTable
from app.preprocessing.csv.models import CSVTable


HIGH_CONFIDENCE = "high_confidence"
REVIEW_REQUIRED = "review_required"

MAX_CELL_WIDTH = 30


def build_report(
    table: CSVTable,
    proposal: NormalizationProposal,
    normalized: NormalizedTable,
    model: str,
) -> dict[str, Any]:
    warnings = _find_warnings(table, proposal) + normalized.warnings

    mapped_sources = {
        mapping.source_column
        for mapping in proposal.mappings
    }

    fields_by_name = {
        field.name: field
        for field in proposal.normalized_schema
    }

    mappings = []

    for mapping in proposal.mappings:
        # A target outside the proposed schema has no dtype or description.
        # It is null here and reported as a warning.
        field = fields_by_name.get(mapping.target_field)

        mappings.append(
            {
                "source": mapping.source_column,
                "target": mapping.target_field,
                "dtype": field.dtype if field else None,
                "confidence": mapping.confidence,
                "status": _review_status(mapping.confidence),
                "description": field.description if field else None,
                "reason": mapping.reason,
            }
        )

    review_required = sum(
        mapping["status"] == REVIEW_REQUIRED
        for mapping in mappings
    )

    columns_mapped = sum(
        column in mapped_sources
        for column in table.columns
    )

    return {
        "mappings": mappings,
        # Each name says what it counts, and "by_gemini" marks what comes
        # from Gemini's proposal.
        "summary": {
            "rows": len(normalized.rows),
            "rows_changed": normalized.rows_changed,
            "rows_with_unconverted_values": (
                normalized.rows_with_unconverted_values
            ),
            "columns_in_file": len(table.columns),
            "columns_mapped_by_gemini": columns_mapped,
            "columns_not_mapped": len(table.columns) - columns_mapped,
            "fields_proposed_by_gemini": len(proposal.normalized_schema),
            "mappings_high_confidence": len(mappings) - review_required,
            "mappings_to_review": review_required,
            "review_threshold": settings.REVIEW_THRESHOLD,
            "warnings": len(warnings),
        },
        "warnings": warnings,
        # Saved unchanged so /normalize can download it as an Excel file.
        "normalized": {
            "columns": normalized.columns,
            "rows": normalized.rows,
        },
        "model": model,
    }


def format_report(
    table: CSVTable,
    proposal: NormalizationProposal,
    normalized: NormalizedTable,
    model: str,
    max_rows: int = 10,
) -> str:
    lines = [
        f"=== Normalization result ({model}) ===",
        "",
        "Proposed schema:",
        *_format_table(
            ["field", "dtype", "text_case", "description"],
            [
                [field.name, field.dtype, field.text_case, field.description]
                for field in proposal.normalized_schema
            ],
        ),
        "",
        "Mappings:",
        *_format_table(
            ["source", "target", "confidence", "status", "reason"],
            [
                [
                    mapping.source_column,
                    mapping.target_field,
                    f"{mapping.confidence:.2f}",
                    _review_status(mapping.confidence),
                    mapping.reason,
                ]
                for mapping in proposal.mappings
            ],
        ),
    ]

    warnings = _find_warnings(table, proposal) + normalized.warnings

    if warnings:
        lines += [
            "",
            "Warnings:",
            *(f"  - {warning}" for warning in warnings),
        ]

    preview_rows = normalized.rows[:max_rows]

    lines += [
        "",
        f"Normalized rows ({len(preview_rows)} of {len(normalized.rows)}):",
        *_format_table(
            normalized.columns,
            [
                [row[column] for column in normalized.columns]
                for row in preview_rows
            ],
        ),
    ]

    return "\n".join(lines)


def _review_status(confidence: float) -> str:
    if confidence >= settings.REVIEW_THRESHOLD:
        return HIGH_CONFIDENCE

    return REVIEW_REQUIRED


def _sources_by_target(
    proposal: NormalizationProposal,
) -> dict[str, list[str]]:
    sources_by_target: dict[str, list[str]] = {}

    for mapping in proposal.mappings:
        sources_by_target.setdefault(
            mapping.target_field,
            [],
        ).append(mapping.source_column)

    return sources_by_target


def _find_warnings(
    table: CSVTable,
    proposal: NormalizationProposal,
) -> list[str]:
    warnings: list[str] = []

    schema_fields = {
        field.name
        for field in proposal.normalized_schema
    }

    sources_by_target = _sources_by_target(proposal)

    mapped_sources = {
        mapping.source_column
        for mapping in proposal.mappings
    }

    for column in table.columns:
        if column not in mapped_sources:
            warnings.append(
                f"'{column}' has no mapping and keeps its original name."
            )

    for mapping in proposal.mappings:
        if mapping.source_column not in table.columns:
            warnings.append(
                f"Mapping source '{mapping.source_column}' is not a "
                "column in the CSV."
            )

        if mapping.target_field not in schema_fields:
            warnings.append(
                f"Mapping target '{mapping.target_field}' is not in the "
                "proposed schema."
            )

    for target, sources in sources_by_target.items():
        if len(sources) > 1:
            warnings.append(
                f"{', '.join(sources)} all map to '{target}'."
            )

    for field in proposal.normalized_schema:
        if field.name not in sources_by_target:
            warnings.append(
                f"Proposed field '{field.name}' has no source column."
            )

    return warnings


def _format_table(
    headers: list[str],
    rows: list[list[str]],
) -> list[str]:
    # Every column except the last is truncated and padded. The last column
    # is left whole so long text such as reasons stays readable.
    cells = [
        [
            _clean_cell(value, truncate=index < len(headers) - 1)
            for index, value in enumerate(row)
        ]
        for row in [headers, *rows]
    ]

    widths = [
        max(len(row[index]) for row in cells)
        for index in range(len(headers))
    ]

    lines: list[str] = []

    for row_index, row in enumerate(cells):
        padded = [
            value.ljust(width)
            for value, width in zip(row[:-1], widths)
        ]

        lines.append("  " + "  ".join([*padded, row[-1]]).rstrip())

        if row_index == 0:
            lines.append(
                "  " + "  ".join("-" * width for width in widths)
            )

    return lines


def _clean_cell(value: str, truncate: bool) -> str:
    value = " ".join(value.split())

    if truncate and len(value) > MAX_CELL_WIDTH:
        return value[: MAX_CELL_WIDTH - 3] + "..."

    return value
