from app.postprocessing.export import export_csv, renamed_columns
from app.preprocessing.csv.models import CSVTable


def test_renamed_columns_keeps_unmapped_names() -> None:
    assert renamed_columns(
        ["emp_no", "notes"],
        {"emp_no": "employee_id"},
    ) == ["employee_id", "notes"]


def test_renamed_columns_keeps_names_unique() -> None:
    assert renamed_columns(
        ["emp_no", "staff_id", "salary"],
        {"emp_no": "employee_id", "staff_id": "employee_id"},
    ) == [
        "employee_id (emp_no)",
        "employee_id (staff_id)",
        "salary",
    ]


def test_export_csv_renames_columns_and_keeps_values() -> None:
    table = CSVTable(
        columns=["emp_no", "notes"],
        rows=[
            {"emp_no": "1001", "notes": "likes, commas"},
            {"emp_no": "1002", "notes": ""},
        ],
    )

    assert export_csv(table, {"emp_no": "employee_id"}) == (
        "employee_id,notes\r\n"
        '1001,"likes, commas"\r\n'
        "1002,\r\n"
    )
