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


def test_dates_are_written_in_iso_format() -> None:
    result = normalize(
        ["27/05/2024", "11/05/2024", "2024-06-01", "2024/06/02"],
        "date",
    )

    # 27/05 shows the column is day/month, so 11/05 is the 11th of May.
    assert column(result) == [
        "2024-05-27",
        "2024-05-11",
        "2024-06-01",
        "2024-06-02",
    ]
    assert result.warnings == []


def test_month_first_dates_are_recognized() -> None:
    result = normalize(["05/27/2024", "05/11/2024"], "date")

    assert column(result) == ["2024-05-27", "2024-05-11"]
    assert result.warnings == []


def test_warns_when_date_order_cannot_be_decided() -> None:
    result = normalize(["03/04/2024", "05/06/2024"], "date")

    assert column(result) == ["2024-04-03", "2024-06-05"]
    assert result.warnings == [
        "Dates in 'source' could be day/month or month/day. They were "
        "read as day/month.",
    ]


def test_datetimes_are_written_in_iso_format() -> None:
    result = normalize(["2024-05-27 14:30", "2024-05-27T08:15:00"], "datetime")

    assert column(result) == ["2024-05-27T14:30:00", "2024-05-27T08:15:00"]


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

    assert column(result) == ["", "", "2024-05-27"]
    assert result.warnings == []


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
