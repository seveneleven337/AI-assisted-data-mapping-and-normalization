"""
Writes the normalized table as CSV.

The values are already normalized by /analyze (app/postprocessing/normalizer.py),
so this only writes the columns and rows it is given, without changing them.
As per our design decisions, the AI decides what each column means and
deterministic code applies that decision to every row.
"""

import csv
import io


def export_csv(
    columns: list[str],
    rows: list[dict[str, str | None]],
) -> str:
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(columns)

    for row in rows:
        # Missing and null cells are written as empty cells.
        writer.writerow([row.get(column) or "" for column in columns])

    return output.getvalue()
