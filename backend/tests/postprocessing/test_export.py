import zipfile
from io import BytesIO
from xml.etree import ElementTree

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from app.postprocessing.export import (
    ANALYSIS_NAMESPACE,
    ANALYSIS_PART,
    export_xlsx,
    read_analysis,
)

# The shape of an /analyze response, with text that is hard to store in XML.
ANALYSIS = {
    "status": True,
    "code": 200,
    "message": "Normalization proposal created.",
    "data": {
        "mappings": [
            {
                "source": "Name",
                "target": "name",
                "confidence": 0.95,
                "reason": '<b> & ]]> "quoted" ä € \x00 ￾',
            },
        ],
        "tokens": None,
        "time": {"gemini_ms": 1234},
    },
}


def read_sheet(content: bytes) -> Worksheet:
    return load_workbook(BytesIO(content)).active


def read_rows(content: bytes) -> list[tuple[str | None, ...]]:
    return list(read_sheet(content).iter_rows(values_only=True))


def test_export_xlsx_writes_columns_and_rows_unchanged() -> None:
    content = export_xlsx(
        ["employee_id", "notes"],
        [
            {"employee_id": "1001", "notes": "likes, commas"},
            {"employee_id": "1002", "notes": "line\nbreak"},
        ],
    )

    assert read_sheet(content).title == "Export"
    assert read_rows(content) == [
        ("employee_id", "notes"),
        ("1001", "likes, commas"),
        ("1002", "line\nbreak"),
    ]


def test_export_xlsx_writes_missing_null_and_empty_cells_as_empty() -> None:
    content = export_xlsx(
        ["employee_id", "notes"],
        [
            {"employee_id": "1001"},
            {"employee_id": None, "notes": "late"},
            {"employee_id": "1003", "notes": ""},
        ],
    )

    assert read_rows(content) == [
        ("employee_id", "notes"),
        ("1001", None),
        (None, "late"),
        ("1003", None),
    ]


def test_export_xlsx_keeps_column_order_and_ignores_extra_keys() -> None:
    content = export_xlsx(
        ["salary", "salary_currency"],
        [
            {
                "salary_currency": "EUR",
                "salary": "6959",
                "unknown": "ignored",
            },
        ],
    )

    assert read_rows(content) == [
        ("salary", "salary_currency"),
        ("6959", "EUR"),
    ]


def test_export_xlsx_writes_every_value_as_text() -> None:
    # Numbers stay text so identifiers keep their leading zeros.
    values = ["00123", "3200", "1234.50", "27.05.2024", "true"]
    content = export_xlsx(
        ["value"],
        [{"value": value} for value in values],
    )

    cells = [row[0] for row in read_sheet(content).iter_rows(min_row=2)]

    assert [cell.value for cell in cells] == values
    assert {cell.data_type for cell in cells} == {"s"}


def test_export_xlsx_does_not_write_formulas() -> None:
    values = ["=1+1", '=HYPERLINK("https://example.com","x")', "+1", "@A1"]
    content = export_xlsx(
        ["=column"],
        [{"=column": value} for value in values],
    )

    cells = [row[0] for row in read_sheet(content).iter_rows()]

    assert [cell.value for cell in cells] == ["=column", *values]
    assert {cell.data_type for cell in cells} == {"s"}


def test_export_xlsx_removes_characters_excel_cannot_store() -> None:
    content = export_xlsx(
        ["notes"],
        [{"notes": "a\x00b\x1fc\td"}],
    )

    # Tabs and line breaks are allowed and kept.
    assert read_rows(content)[1] == ("abc\td",)


def test_export_xlsx_stores_the_analysis_in_its_metadata() -> None:
    content = export_xlsx(["name"], [{"name": "Alice"}], analysis=ANALYSIS)

    assert read_analysis(content) == ANALYSIS

    # The table is unchanged and the workbook still opens.
    assert read_rows(content) == [("name",), ("Alice",)]


def test_export_xlsx_links_the_analysis_part() -> None:
    content = export_xlsx(["name"], [], analysis=ANALYSIS)

    with zipfile.ZipFile(BytesIO(content)) as archive:
        assert archive.testzip() is None

        parts = {
            name: ElementTree.fromstring(archive.read(name))
            for name in archive.namelist()
            if name.endswith((".xml", ".rels"))
        }

    package = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    assert parts[ANALYSIS_PART].tag == f"{{{ANALYSIS_NAMESPACE}}}analysis"

    overrides = {
        override.get("PartName"): override.get("ContentType")
        for override in parts["[Content_Types].xml"]
    }
    assert overrides["/customXml/itemProps1.xml"] == (
        "application/vnd.openxmlformats-officedocument.customXmlProperties+xml"
    )

    workbook_relationships = list(parts["xl/_rels/workbook.xml.rels"])
    assert {
        (relationship.get("Type"), relationship.get("Target"))
        for relationship in workbook_relationships
    } >= {(f"{office}/customXml", "../customXml/item1.xml")}
    assert len({r.get("Id") for r in workbook_relationships}) == len(
        workbook_relationships
    )

    [item_relationship] = parts["customXml/_rels/item1.xml.rels"]
    assert item_relationship.tag == f"{package}Relationship"
    assert item_relationship.get("Type") == f"{office}/customXmlProps"
    assert item_relationship.get("Target") == "itemProps1.xml"


def test_export_xlsx_without_analysis_has_no_metadata() -> None:
    content = export_xlsx(["name"], [{"name": "Alice"}])

    assert read_analysis(content) is None
