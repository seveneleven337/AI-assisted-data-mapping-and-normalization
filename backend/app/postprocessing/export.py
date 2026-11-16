"""
Writes the normalized table as an Excel workbook (.xlsx).

The values are already normalized by /analyze (app/postprocessing/normalizer.py),
so this only writes the columns and rows it is given, without changing them.
As per our design decisions, the AI decides what each column means and
deterministic code applies that decision to every row.

Every value is written as text, exactly as in the /analyze report, so
identifiers such as 00123 keep their leading zeros.

The /analyze response, when given, is stored in the file as a custom XML part
(customXml/item1.xml), where Office files keep data for other programs. Excel
keeps it when the file is saved again but does not show it. The part holds the
JSON in an <analysis> element. `read_analysis` reads it back; other programs
can unzip the file and read that element.
"""

import json
import zipfile
from io import BytesIO
from typing import Any
from uuid import uuid4
from xml.etree import ElementTree

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.worksheet._write_only import WriteOnlyWorksheet


ANALYSIS_PART = "customXml/item1.xml"
ANALYSIS_NAMESPACE = "urn:data-normalization-engine:analysis"

_ITEM_PROPERTIES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
    '<ds:datastoreItem ds:itemID="{{{item_id}}}" '
    'xmlns:ds="http://schemas.openxmlformats.org/officeDocument/2006/customXml">'
    "<ds:schemaRefs/></ds:datastoreItem>"
)

_ITEM_RELATIONSHIPS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps" '
    'Target="itemProps1.xml"/>'
    "</Relationships>"
)

# Added to the parts openpyxl writes, before their closing tag. The item
# itself needs no content type, because .xml parts default to application/xml.
_PART_ADDITIONS = {
    "[Content_Types].xml": (
        b"</Types>",
        b'<Override PartName="/customXml/itemProps1.xml" '
        b'ContentType="application/vnd.openxmlformats-officedocument.customXmlProperties+xml"/>',
    ),
    "xl/_rels/workbook.xml.rels": (
        b"</Relationships>",
        b'<Relationship Id="rIdAnalysis" '
        b'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" '
        b'Target="../customXml/item1.xml"/>',
    ),
}


def export_xlsx(
    columns: list[str],
    rows: list[dict[str, str | None]],
    analysis: dict[str, Any] | None = None,
) -> bytes:
    # Write-only mode streams the rows into the file instead of keeping an
    # object for every cell, so large tables need much less memory.
    workbook = Workbook(write_only=True)
    worksheet = workbook.create_sheet("Export")

    # Write headers
    worksheet.append([_cell(worksheet, column) for column in columns])

    # Write data rows
    for row in rows:
        worksheet.append(
            [_cell(worksheet, row.get(column)) for column in columns]
        )

    # Save workbook to memory
    output = BytesIO()
    workbook.save(output)

    if analysis is None:
        return output.getvalue()

    return _add_analysis(output.getvalue(), analysis)


def read_analysis(content: bytes) -> dict[str, Any] | None:
    """Return the /analyze response stored in an exported workbook, or None
    if it has none."""
    with zipfile.ZipFile(BytesIO(content)) as archive:
        if ANALYSIS_PART not in archive.namelist():
            return None

        element = ElementTree.fromstring(archive.read(ANALYSIS_PART))

    return json.loads(element.text)


def _cell(
    worksheet: WriteOnlyWorksheet,
    value: str | None,
) -> Cell | None:
    # Missing, null and empty values are written as empty cells.
    if not value:
        return None

    # The only change to a value: Excel cannot store control characters such
    # as \x00, and openpyxl refuses to write them.
    cell = WriteOnlyCell(worksheet, ILLEGAL_CHARACTERS_RE.sub("", value))

    # openpyxl stores text that starts with = as a formula, so a value such
    # as =HYPERLINK(...) would run when the file is opened. Keep it text.
    cell.data_type = "s"

    return cell


def _add_analysis(content: bytes, analysis: dict[str, Any]) -> bytes:
    # openpyxl cannot write custom XML parts, so the part is added to the
    # finished workbook, which is a zip archive.
    element = ElementTree.Element("analysis", xmlns=ANALYSIS_NAMESPACE)

    # ASCII only, so no character in the data can make the XML invalid.
    element.text = json.dumps(analysis, ensure_ascii=True)

    new_parts = {
        ANALYSIS_PART: ElementTree.tostring(
            element,
            encoding="UTF-8",
            xml_declaration=True,
        ),
        "customXml/itemProps1.xml": _ITEM_PROPERTIES.format(
            item_id=str(uuid4()).upper(),
        ).encode(),
        "customXml/_rels/item1.xml.rels": _ITEM_RELATIONSHIPS.encode(),
    }

    output = BytesIO()

    with (
        zipfile.ZipFile(BytesIO(content)) as source,
        zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target,
    ):
        for part in source.infolist():
            data = source.read(part)

            if part.filename in _PART_ADDITIONS:
                closing_tag, addition = _PART_ADDITIONS[part.filename]
                data = data.replace(closing_tag, addition + closing_tag)

            target.writestr(part, data)

        for name, data in new_parts.items():
            target.writestr(name, data)

    return output.getvalue()
