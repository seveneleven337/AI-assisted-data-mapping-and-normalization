"""
Writes the normalized table as CSV.

For now, normalizing only renames the columns using the mappings. Values are
written unchanged, because value transformations are a later stage of the
system. As per our design decisions, the AI decides what each column means
and deterministic code applies that decision to every row.
"""

import csv
import io

from app.preprocessing.csv.models import CSVTable


def renamed_columns(
    columns: list[str],
    target_by_source: dict[str, str],
) -> list[str]:
    names = [
        target_by_source.get(column, column)
        for column in columns
    ]

    # Two columns end up with the same name when they map to the same target.
    # They keep their source name in brackets so every name stays unique and
    # no column overwrites another.
    return [
        f"{name} ({column})" if names.count(name) > 1 else name
        for name, column in zip(names, columns)
    ]


def export_csv(
    table: CSVTable,
    target_by_source: dict[str, str],
) -> str:
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(renamed_columns(table.columns, target_by_source))

    for row in table.rows:
        writer.writerow([row.get(column, "") for column in table.columns])

    return output.getvalue()
