import csv
import io

from app.models.evaluation import GroundTruthItem
from app.models.ground_truth import GroundTruthFile
from app.services.format_rules import parse_format_rule

MAX_BYTES = 5 * 1024 * 1024
META = ("source", "accepted_names", "category")


def _label(cell: str) -> str:
    return cell.strip().casefold()


def parse_ground_truth_file(content: bytes) -> GroundTruthFile:
    """Parse an uploaded ground truth CSV. Raises ValueError with a readable message."""
    if len(content) > MAX_BYTES:
        raise ValueError("file is larger than 5 MB")
    try:
        text = content.decode("utf-8-sig")  # also strips the BOM Excel adds
    except UnicodeDecodeError:
        raise ValueError("file is not UTF-8 (in Excel use 'Save as > CSV UTF-8')")
    if not text.strip():
        raise ValueError("file is empty")

    delimiter = max(",;\t", key=text.splitlines()[0].count)  # many Excel locales use ';'
    table = [
        (n, row)
        for n, row in enumerate(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter), start=1)
        if any(c.strip() for c in row)
    ]
    first_n, first_row = table[0]
    if _label(first_row[0]) != META[0]:
        raise ValueError(f"row {first_n} must start with '{META[0]}'")
    if len(table) < 3:
        raise ValueError("expected at least 3 metadata rows (source, accepted_names, category)")

    for (n, row), label in zip(table, META):
        if _label(row[0]) != label:
            raise ValueError(f"row {n} must start with '{label}'")

    # Width comes from the source row; Excel pads other rows with empty cells
    source_row = table[0][1]
    width = len(source_row)
    while width > 1 and not source_row[width - 1].strip():
        width -= 1
    if width < 2:
        raise ValueError("no data columns (the source row has no names after the label)")

    def cells(n: int, row: list[str]) -> list[str]:
        if any(c.strip() for c in row[width:]):
            raise ValueError(f"row {n} has more cells than the source row")
        return (row + [""] * width)[1:width]

    sources = [c.strip() for c in cells(*table[0])]
    accepted = cells(*table[1])
    categories = [c.strip() for c in cells(*table[2])]

    items, columns, seen_sources = [], [], set()
    for j, (source, names, category) in enumerate(zip(sources, accepted, categories), start=1):
        if not source:
            raise ValueError(f"column {j}: source name is empty")
        if source in seen_sources:
            raise ValueError(f"source '{source}' appears twice")
        seen_sources.add(source)

        aliases = [a.strip() for a in names.split("|")]
        if not all(aliases):
            raise ValueError(f"column '{source}': accepted names are empty or contain an empty alias")
        if len(set(aliases)) != len(aliases):
            raise ValueError(f"column '{source}': duplicate accepted name")
        if not category:
            raise ValueError(f"column '{source}': category is empty")
        if aliases[0] in columns:
            raise ValueError(f"'{aliases[0]}' is the first accepted name of more than one column")

        columns.append(aliases[0])
        items.append(GroundTruthItem(
            source_field=source,
            ground_truth_schema_field="|".join(aliases),
            difficulty_category=category,
        ))

    start, format_row = 3, None
    if len(table) > 3 and _label(table[3][1][0]) == "format":
        format_row, start = table[3], 4

    rows = []
    for n, row in table[start:]:
        if _label(row[0]) != "value":
            raise ValueError(f"row {n} must start with 'value'")
        rows.append(dict(zip(columns, cells(n, row))))

    formats: dict[str, str] = {}
    if format_row is not None:
        canonical = dict(zip(sources, columns))
        for source, spec in zip(sources, (c.strip() for c in cells(*format_row))):
            if not spec or spec.casefold() == "none":
                continue
            try:
                parse_format_rule(spec, [r[canonical[source]] for r in rows])
            except ValueError as e:
                raise ValueError(f"column '{source}': {e}")
            formats[source] = spec

    return GroundTruthFile(items=items, columns=columns, rows=rows, formats=formats)