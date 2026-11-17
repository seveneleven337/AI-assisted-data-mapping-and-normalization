import re
from datetime import datetime

import pytest

from app.genai.response.models import NormalizationProposal
from app.postprocessing.normalizer import NormalizedTable, normalize_table
from app.preprocessing.csv.models import CSVTable


def normalize(
    values: list[str],
    dtype: str,
    text_case: str = "none",
) -> NormalizedTable:
    table = CSVTable(
        columns=["source"],
        rows=[{"source": value} for value in values],
    )

    proposal = build_proposal(
        [("field", dtype, text_case)],
        [("source", "field")],
    )

    return normalize_table(table, proposal)


def build_proposal(
    fields: list[tuple[str, str, str]],
    mappings: list[tuple[str, str]],
) -> NormalizationProposal:
    return NormalizationProposal.model_validate(
        {
            "normalized_schema": [
                {
                    "name": name,
                    "dtype": dtype,
                    "text_case": text_case,
                    "description": f"The {name}.",
                }
                for name, dtype, text_case in fields
            ],
            "mappings": [
                {
                    "source_column": source,
                    "target_field": target,
                    "confidence": 0.99,
                    "reason": f"{source} looks like {target}.",
                }
                for source, target in mappings
            ],
        }
    )


def column(result: NormalizedTable, name: str = "field") -> list[str]:
    return [row[name] for row in result.rows]


DD_MM_YYYY = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})")
DD_MM_YYYY_TIME = re.compile(
    r"(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2}):(\d{2})"
)


def assert_dd_mm_yyyy(value: str, with_time: bool = False) -> None:
    """Check that a normalized date is a real day written as dd.mm.yyyy,
    followed by HH:MM:SS for datetimes."""
    pattern = DD_MM_YYYY_TIME if with_time else DD_MM_YYYY
    match = pattern.fullmatch(value)

    assert match is not None, f"{value!r} is not written as dd.mm.yyyy"

    day, month, year, *clock = (int(part) for part in match.groups())

    # Raises for a day or time that does not exist, such as 31.02.2024.
    datetime(year, month, day, *clock)


@pytest.mark.parametrize(
    ("text_case", "value", "expected"),
    [
        ("title", "FINANCIAL ANALYST", "Financial Analyst"),
        ("title", "MEIKÄLÄINEN MATTI", "Meikäläinen Matti"),
        ("title", "r&d", "R&D"),
        ("title", "anne-marie o'neil", "Anne-Marie O'neil"),
        ("title", "3rd floor", "3rd Floor"),
        ("lower", "Alice@Example.COM", "alice@example.com"),
        ("upper", "fi-01", "FI-01"),
        ("none", "Free Text, as Written", "Free Text, as Written"),
    ],
)
def test_string_values_get_the_proposed_case(
    text_case: str,
    value: str,
    expected: str,
) -> None:
    result = normalize([value], "string", text_case)

    assert column(result) == [expected]


def test_string_values_get_spaces_cleaned() -> None:
    result = normalize(["  On   Leave "], "string")

    assert column(result) == ["On Leave"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3200", "3200"),
        ("+3200", "3200"),
        ("-15", "-15"),
        ("1,234", "1234"),
        ("1,234,567", "1234567"),
        ("1.234.567", "1234567"),
        ("1 000 000", "1000000"),
        ("12.0", "12"),
    ],
)
def test_integer_values_are_read_as_numbers(
    value: str,
    expected: str,
) -> None:
    result = normalize([value], "integer")

    assert column(result) == [expected]
    assert result.warnings == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3.5", "3.5"),
        ("3,5", "3.5"),
        ("0,125", "0.125"),
        ("1,234.50", "1234.50"),
        ("1.234,50", "1234.50"),
        (".5", "0.5"),
    ],
)
def test_float_values_are_read_as_numbers(
    value: str,
    expected: str,
) -> None:
    result = normalize([value], "float")

    assert column(result) == [expected]


@pytest.mark.parametrize(
    ("value", "amount", "currency"),
    [
        ("6959 EUR", "6959", "EUR"),
        ("6959eur", "6959", "EUR"),
        ("€1,234", "1234", "EUR"),
        ("1 234 €", "1234", "EUR"),
        ("$-5", "-5", "USD"),
        ("-£5", "-5", "GBP"),
        ("SEK 300", "300", "SEK"),
    ],
)
def test_currency_is_moved_to_its_own_column(
    value: str,
    amount: str,
    currency: str,
) -> None:
    result = normalize([value], "integer")

    assert result.columns == ["field", "field_currency"]
    assert result.rows == [
        {"field": amount, "field_currency": currency},
    ]


def test_currency_column_is_empty_for_values_without_currency() -> None:
    result = normalize(["3200 EUR", "4100", ""], "integer")

    assert column(result, "field_currency") == ["EUR", "", ""]


def test_no_currency_column_without_currencies() -> None:
    result = normalize(["3200", "4100"], "integer")

    assert result.columns == ["field"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Yes", "true"),
        ("y", "true"),
        ("TRUE", "true"),
        ("1", "true"),
        ("no", "false"),
        ("F", "false"),
        ("0", "false"),
    ],
)
def test_boolean_values_become_true_or_false(
    value: str,
    expected: str,
) -> None:
    result = normalize([value], "boolean")

    assert column(result) == [expected]


def test_ids_keep_only_their_numbers_when_the_letters_are_the_same() -> None:
    result = normalize(
        ["emp-1000", "1001", "EMP_1002", "Emp 1003", "#1004", "1005.0"],
        "identifier",
    )

    assert column(result) == ["1000", "1001", "1002", "1003", "1004", "1005"]
    assert result.warnings == [
        "Letters and symbols that do not tell the IDs apart were removed "
        "from 'source', for example 'emp-1000' became 1000.",
    ]


def test_ids_with_the_same_letters_everywhere_keep_only_their_numbers() -> None:
    result = normalize(["EMP-0042", "EMP-0043", "emp0044"], "identifier")

    # Leading zeros are part of the number as written.
    assert column(result) == ["0042", "0043", "0044"]


def test_ids_written_the_same_way_become_the_same_number() -> None:
    result = normalize(["EMP-1000", "emp1000", "1001"], "identifier")

    assert column(result) == ["1000", "1000", "1001"]


def test_ids_keep_different_letters_that_tell_them_apart() -> None:
    result = normalize(["HR-1001", "IT-1001", "hr-1002"], "identifier", "upper")

    assert column(result) == ["HR-1001", "IT-1001", "HR-1002"]
    assert result.warnings == []


@pytest.mark.parametrize(
    "values",
    [
        ["X7K9P2", "1001", "emp-1002"],
        ["1001A", "1001B", "1002"],
        ["emp-1000", "E-1001"],
    ],
)
def test_ids_keep_letters_that_are_part_of_them(values: list[str]) -> None:
    result = normalize(values, "identifier")

    assert column(result) == values
    assert result.warnings == []


def test_ids_are_kept_when_removing_letters_would_join_two_ids() -> None:
    result = normalize(["emp-1000", "1000", "emp-1001"], "identifier")

    assert column(result) == ["emp-1000", "1000", "emp-1001"]
    assert result.warnings == [
        "Removing the letters from the IDs in 'source' would make "
        "'emp-1000' and '1000' the same ID, so the IDs were kept as written.",
    ]


def test_ids_without_letters_are_unchanged() -> None:
    result = normalize(["1001", " 1002 ", ""], "identifier")

    assert column(result) == ["1001", "1002", ""]
    assert result.warnings == []


def test_values_without_a_number_are_not_ids() -> None:
    result = normalize(["emp-1000", "1001", "N/A"], "identifier")

    assert column(result) == ["1000", "1001", "N/A"]
    assert result.warnings == [
        "Letters and symbols that do not tell the IDs apart were removed "
        "from 'source', for example 'emp-1000' became 1000.",
        "1 of 3 values in 'source' could not be converted to identifier and "
        "were kept as they are, for example 'N/A'.",
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("M. Meikäläinen 0", "M. Meikäläinen"),
        ("MEIKÄLÄINEN MATTI 1", "Meikäläinen Matti"),
        ("Matti #12", "Matti"),
        ("Matti (3)", "Matti"),
        ("Matti - 4", "Matti"),
        ("Matti5 Meikäläinen", "Matti Meikäläinen"),
        ("7 Matti Meikäläinen", "Matti Meikäläinen"),
        ("Meikäläinen, Matti 8", "Meikäläinen, Matti"),
        ("Anna-Liisa Virtanen", "Anna-Liisa Virtanen"),
    ],
)
def test_person_names_lose_their_numbers(value: str, expected: str) -> None:
    result = normalize([value], "person_name", "title")

    assert column(result) == [expected]


def test_warns_when_numbers_are_removed_from_names() -> None:
    result = normalize(
        ["Anna Virtanen", "M. Meikäläinen 0", "MEIKÄLÄINEN MATTI 1"],
        "person_name",
        "title",
    )

    assert result.warnings == [
        "Numbers were removed from the names in 'source', for example "
        "'M. Meikäläinen 0' became 'M. Meikäläinen'.",
    ]


def test_person_names_without_numbers_have_no_warning() -> None:
    result = normalize(["anna virtanen"], "person_name", "title")

    assert column(result) == ["Anna Virtanen"]
    assert result.warnings == []


def test_values_that_are_only_numbers_are_not_names() -> None:
    result = normalize(["Anna Virtanen", "1001", "#2"], "person_name")

    assert column(result) == ["Anna Virtanen", "1001", "#2"]
    assert result.warnings == [
        "2 of 3 values in 'source' could not be converted to person_name "
        "and were kept as they are, for example '1001', '#2'.",
    ]


# 27 May 2024, written in every way the normalizer reads.
SAME_DAY = [
    "2024-05-27",
    "2024/05/27",
    "2024.05.27",
    "2024-5-27",
    "27.05.2024",
    "27.5.2024",
    "27/05/2024",
    "27-05-2024",
    "27 / 05 / 2024",
    "27.05.2024.",
    "27.05.24",
    "'27.05.2024",
    "27 May 2024",
    "27 MAY 2024",
    "27-May-2024",
    "27 May 24",
    "May 27, 2024",
    "May 27 2024",
    "May 27 '24",
    "27th May 2024",
    "27th of May, 2024",
    "May 27th, 2024",
    "Monday, 27 May 2024",
    "Mon 27.05.2024",
    "2024 May 27",
    "27. toukokuuta 2024",
    "27 toukokuu 2024",
    "ma 27.5.2024",
    "pe 27.05.24",
    "27/05/2024 00:00:00",
    "2024-05-27T00:00:00Z",
]


@pytest.mark.parametrize("value", SAME_DAY)
def test_dates_are_written_as_dd_mm_yyyy(value: str) -> None:
    result = normalize([value], "date")

    assert column(result) == ["27.05.2024"]
    assert_dd_mm_yyyy(column(result)[0])


def test_a_column_of_mixed_formats_is_written_in_one_format() -> None:
    others = {
        "03/04/2024": "03.04.2024",
        "1st Jan 2024": "01.01.2024",
        "29.02.2024": "29.02.2024",
        "31-12-1999": "31.12.1999",
        "Sept 3, 2024": "03.09.2024",
        "15. joulukuuta 2023": "15.12.2023",
    }

    result = normalize([*SAME_DAY, *others], "date")

    for value in column(result):
        assert_dd_mm_yyyy(value)

    assert column(result) == ["27.05.2024"] * len(SAME_DAY) + list(
        others.values()
    )


def test_day_month_order_is_taken_from_the_column() -> None:
    result = normalize(
        ["27/05/2024", "11/05/2024", "2024-06-01", "2024/06/02"],
        "date",
    )

    # 27/05 shows the column is day/month, so 11/05 is the 11th of May.
    assert column(result) == [
        "27.05.2024",
        "11.05.2024",
        "01.06.2024",
        "02.06.2024",
    ]
    assert result.warnings == []


def test_month_first_dates_are_recognized() -> None:
    result = normalize(["05/27/2024", "05/11/2024", "5/27/24"], "date")

    assert column(result) == ["27.05.2024", "11.05.2024", "27.05.2024"]
    assert result.warnings == [
        "Two-digit years in 'source' were read as years from 1930 to "
        "2029, for example '5/27/24' as 27.05.2024.",
    ]


def test_warns_when_date_order_cannot_be_decided() -> None:
    result = normalize(["03/04/2024", "05/06/2024", "05/05/2024"], "date")

    assert column(result) == ["03.04.2024", "05.06.2024", "05.05.2024"]
    assert result.warnings == [
        "Dates in 'source' could be day/month or month/day. They were "
        "read as day/month.",
    ]


def test_no_order_warning_when_every_date_reads_the_same() -> None:
    result = normalize(["01/01/2024", "05/05/2024", "2024-02-03"], "date")

    assert column(result) == ["01.01.2024", "05.05.2024", "03.02.2024"]
    assert result.warnings == []


def test_columns_mixing_both_orders_read_each_date_the_only_way_it_can() -> None:
    result = normalize(
        ["27/05/2024", "12/31/2024", "13/01/2024", "03/04/2024"],
        "date",
    )

    # Two dates can only be day/month and one only month/day, so 03/04 is
    # read as day/month.
    assert column(result) == [
        "27.05.2024",
        "31.12.2024",
        "13.01.2024",
        "03.04.2024",
    ]
    assert result.warnings == [
        "Dates in 'source' mix day/month and month/day, for example "
        "'27/05/2024' and '12/31/2024'. Each was read the only way it can "
        "be. Dates that could be either were read as day/month.",
    ]


def test_two_digit_years_are_read_from_1930_to_2029() -> None:
    result = normalize(["27.05.24", "15.06.29", "01.01.30", "31.12.99"], "date")

    assert column(result) == [
        "27.05.2024",
        "15.06.2029",
        "01.01.1930",
        "31.12.1999",
    ]
    assert result.warnings == [
        "Two-digit years in 'source' were read as years from 1930 to "
        "2029, for example '27.05.24' as 27.05.2024.",
    ]


def test_times_are_removed_from_dates() -> None:
    result = normalize(
        ["21/05/2024 00:00:00", "2024-05-27T14:30:00Z", "28.05.2024 klo 9.15"],
        "date",
    )

    assert column(result) == ["21.05.2024", "27.05.2024", "28.05.2024"]
    assert result.warnings == [
        "Times in 'source' were removed because the field is a date, for "
        "example '2024-05-27T14:30:00Z'.",
    ]


@pytest.mark.parametrize(
    "value",
    [
        "31.02.2024",
        "29.02.2023",
        "00.05.2024",
        "32.01.2024",
        "27.13.2024",
        "13/13/2024",
        "2024-13-01",
        "0000-00-00",
        "31 April 2024",
        "28.05.2024 25:00",
        "May 2024",
        "05/2024",
        "2024",
        "27.05.024",
        "1.2.3",
        "27/05-2024",
        "Maybe 27, 2024",
        "14:30",
        "not a date",
    ],
)
def test_impossible_or_incomplete_dates_are_kept(value: str) -> None:
    result = normalize([value], "date")

    assert column(result) == [value]
    assert result.warnings == [
        f"1 of 1 values in 'source' could not be converted to date and were "
        f"kept as they are, for example {value!r}.",
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2024-05-27 14:30", "27.05.2024 14:30:00"),
        ("2024-05-27T08:15:00", "27.05.2024 08:15:00"),
        ("2024-05-27T14:30:15.123", "27.05.2024 14:30:15"),
        ("27/05/2024 14:30:15", "27.05.2024 14:30:15"),
        ("27.05.2024 klo 14.30", "27.05.2024 14:30:00"),
        ("May 27, 2024 2:30 PM", "27.05.2024 14:30:00"),
        ("27 May 2024 12:05 a.m.", "27.05.2024 00:05:00"),
        ("27 May 2024 12:05 pm", "27.05.2024 12:05:00"),
    ],
)
def test_datetimes_are_written_as_dd_mm_yyyy_with_time(
    value: str,
    expected: str,
) -> None:
    result = normalize([value], "datetime")

    assert column(result) == [expected]
    assert_dd_mm_yyyy(expected, with_time=True)
    assert result.warnings == []


def test_time_zones_are_removed_from_datetimes() -> None:
    result = normalize(
        ["2024-05-27T14:30:00+03:00", "2024-05-27T11:30:00Z"],
        "datetime",
    )

    assert column(result) == ["27.05.2024 14:30:00", "27.05.2024 11:30:00"]
    assert result.warnings == [
        "Time zones in 'source' were removed and the times kept as written, "
        "for example '2024-05-27T14:30:00+03:00'.",
    ]


@pytest.mark.parametrize(
    "value",
    ["2024-05-27", "27.05.2024 24:00", "27.05.2024 13:00 PM", "14:30"],
)
def test_datetimes_without_a_valid_time_are_kept(value: str) -> None:
    result = normalize([value], "datetime")

    assert column(result) == [value]


def test_values_that_cannot_be_converted_are_kept_and_reported() -> None:
    result = normalize(
        ["emp-1000", "1001", "emp-1003", "emp-1000", "12.5"],
        "integer",
    )

    assert column(result) == ["emp-1000", "1001", "emp-1003", "emp-1000", "12.5"]
    assert result.warnings == [
        "4 of 5 values in 'source' could not be converted to integer and "
        "were kept as they are, for example 'emp-1000', 'emp-1003', "
        "'12.5'.",
    ]


def test_values_that_cannot_be_converted_keep_their_spaces() -> None:
    result = normalize([" not a date "], "date")

    assert column(result) == [" not a date "]


def test_empty_values_stay_empty_without_warning() -> None:
    result = normalize(["", "   ", "2024-05-27"], "date")

    assert column(result) == ["", "", "27.05.2024"]
    assert result.warnings == []


def test_counts_rows_the_proposal_changed_and_rows_it_could_not_convert() -> None:
    table = CSVTable(
        columns=["name", "salary", "notes"],
        rows=[
            # Only the column names change.
            {"name": "Alice", "salary": "3200", "notes": "x"},
            # Case and currency change.
            {"name": "BOB", "salary": "4100 EUR", "notes": "y"},
            # The salary cannot be converted.
            {"name": "Carol", "salary": "a lot", "notes": "z"},
            # Changed, and one value cannot be converted.
            {"name": "  dave ", "salary": "n/a", "notes": "w"},
        ],
    )
    proposal = build_proposal(
        [("full_name", "string", "title"), ("pay", "integer", "none")],
        [("name", "full_name"), ("salary", "pay")],
    )

    result = normalize_table(table, proposal)

    assert result.rows_changed == 2
    assert result.rows_with_unconverted_values == 2


def test_unmapped_columns_and_unknown_targets_are_copied_unchanged() -> None:
    table = CSVTable(
        columns=["notes", "pay"],
        rows=[{"notes": "  FIRST ", "pay": "3200 EUR"}],
    )
    proposal = build_proposal(
        [("employee_id", "integer", "none")],
        [("pay", "salary")],
    )

    result = normalize_table(table, proposal)

    assert result.columns == ["notes", "salary"]
    assert result.rows == [{"notes": "  FIRST ", "salary": "3200 EUR"}]


def test_columns_mapped_to_the_same_target_keep_unique_names() -> None:
    table = CSVTable(
        columns=["emp_no", "staff_id"],
        rows=[{"emp_no": "1001", "staff_id": "2001 EUR"}],
    )
    proposal = build_proposal(
        [("employee_id", "integer", "none")],
        [("emp_no", "employee_id"), ("staff_id", "employee_id")],
    )

    result = normalize_table(table, proposal)

    assert result.columns == [
        "employee_id (emp_no)",
        "employee_id (staff_id)",
        "employee_id_currency",
    ]
    assert result.rows == [
        {
            "employee_id (emp_no)": "1001",
            "employee_id (staff_id)": "2001",
            "employee_id_currency": "EUR",
        },
    ]
