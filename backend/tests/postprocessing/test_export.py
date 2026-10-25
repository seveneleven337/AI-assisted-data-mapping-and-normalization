from app.postprocessing.export import export_csv


def test_export_csv_writes_columns_and_rows_unchanged() -> None:
    assert export_csv(
        ["employee_id", "notes"],
        [
            {"employee_id": "1001", "notes": "likes, commas"},
            {"employee_id": "1002", "notes": ""},
        ],
    ) == (
        "employee_id,notes\r\n"
        '1001,"likes, commas"\r\n'
        "1002,\r\n"
    )


def test_export_csv_writes_missing_and_null_cells_as_empty() -> None:
    assert export_csv(
        ["employee_id", "notes"],
        [
            {"employee_id": "1001"},
            {"employee_id": None, "notes": "late"},
        ],
    ) == (
        "employee_id,notes\r\n"
        "1001,\r\n"
        ",late\r\n"
    )


def test_export_csv_keeps_column_order_and_ignores_extra_keys() -> None:
    assert export_csv(
        ["salary", "salary_currency"],
        [
            {
                "salary_currency": "EUR",
                "salary": "6959",
                "unknown": "ignored",
            },
        ],
    ) == (
        "salary,salary_currency\r\n"
        "6959,EUR\r\n"
    )
