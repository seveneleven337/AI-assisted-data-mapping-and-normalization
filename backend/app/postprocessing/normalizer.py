"""
Normalizes the values of a table using the proposal from Gemini.

Gemini only proposes what each column is: the target field, its dtype and the
text case of its values. This module applies that proposal to every row, so
the normalization itself is done by the backend, not by the language model.

Per dtype:
- string: spaces are trimmed and collapsed, and the proposed text case is
  applied, so all values of a column use the same case.
- integer and float: currency symbols and codes, spaces and thousands
  separators are removed. When a column contains currencies, they are moved
  to a new "<field>_currency" column right after it.
- boolean: yes/no, y/n, true/false, t/f and 1/0 become true or false.
- date and datetime: read from many formats (app/preprocessing/patterns/
  dates.py) and written as dd.mm.yyyy, with HH:MM:SS after datetimes. Whether
  03/04/2024 is day/month or month/day is chosen per column from the values
  themselves, so 27/05/2024 in the same column makes it day/month.
- identifier: reduced to its number, as emp-1000 to 1000, when the letters in
  the column do not tell the IDs apart. Whether they do is decided per column
  from the values themselves. Otherwise it is handled like a string.
- person_name: numbers are removed, as Matti Meikäläinen 1 becomes Matti
  Meikäläinen, and then it is handled like a string.

Empty values stay empty. A value that cannot be converted is kept as it is
and reported as a warning, so no data is lost. Columns that are not mapped to
a field of the proposed schema are copied unchanged.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal

from app.genai.response.models import NormalizationProposal, NormalizedField
from app.preprocessing.csv.models import CSVTable
from app.preprocessing.patterns.dates import (
    LATEST_TWO_DIGIT_YEAR,
    ParsedDate,
    parse_date,
)
from app.preprocessing.patterns.detector import PatternDetector


# Symbols are written as ISO 4217 codes. $ and ¥ are used by several
# currencies; they are read as the most common one.
CURRENCY_CODES_BY_SYMBOL = {
    "€": "EUR",
    "£": "GBP",
    "$": "USD",
    "¥": "JPY",
    "₹": "INR",
}

TRUE_VALUES = frozenset({"true", "yes", "y", "t", "1"})
FALSE_VALUES = frozenset({"false", "no", "n", "f", "0"})

# How many values that could not be converted are shown in a warning.
MAX_EXAMPLES = 3

_UNIT = PatternDetector.CURRENCY_UNIT
_UNIT_BEFORE = re.compile(
    rf"(?P<sign>[+-]?)\s*(?P<unit>{_UNIT})\s*(?P<amount>.+)",
    re.IGNORECASE,
)
_UNIT_AFTER = re.compile(
    rf"(?P<amount>.+?)\s*(?P<unit>{_UNIT})",
    re.IGNORECASE,
)
_DIGITS = re.compile(r"[0-9]+")

# A space between digit groups, as in 1 000 000.
_GROUP_SPACE = re.compile(r"(?<=[0-9])\s(?=[0-9]{3}(?![0-9]))")

# An ID with letters, symbols or nothing before its number, as emp-1000,
# EMP_1000, E1000, No. 1000, #1000 or 1000. Excel sometimes writes whole
# numbers with .0 after them.
_NUMBERED_ID = re.compile(
    r"(?P<letters>[^\W\d_]*)[\s#._:/-]*(?P<number>[0-9]+)(?:\.0)?"
)

# A number in a person's name, alone or with # or brackets, as in Matti 1,
# Matti #1, Matti (1) or Matti1.
_NAME_NUMBER = re.compile(r"[(\[]?\s*#?[0-9]+\s*[)\]]?")

# Left at the start or end of a name once its number is removed, as the - in
# "Matti - 1". A dot is kept at the end, where it ends an initial or Jr.
_NAME_START = " ,;:_/#-."
_NAME_END = " ,;:_/#-"


@dataclass(frozen=True)
class NormalizedTable:
    columns: list[str]
    rows: list[dict[str, str]]
    warnings: list[str]
    # Rows where the proposal changed at least one value. Renaming a column
    # does not change its values.
    rows_changed: int = 0
    # Rows with at least one value that could not be converted.
    rows_with_unconverted_values: int = 0


@dataclass(frozen=True)
class _Value:
    text: str
    currency: str = ""


@dataclass(frozen=True)
class _Column:
    name: str
    source: str
    values: list[str]


_Converter = Callable[[str], _Value | None]


def normalize_table(
    table: CSVTable,
    proposal: NormalizationProposal,
) -> NormalizedTable:
    target_by_source = {
        mapping.source_column: mapping.target_field
        for mapping in proposal.mappings
    }

    fields_by_name = {
        field.name: field
        for field in proposal.normalized_schema
    }

    columns: list[_Column] = []
    warnings: list[str] = []
    changed_rows: set[int] = set()
    unconverted_rows: set[int] = set()

    for source in table.columns:
        values = [row.get(source, "") for row in table.rows]
        target = target_by_source.get(source)
        field = fields_by_name.get(target) if target is not None else None

        if field is None:
            # Unmapped columns and targets outside the proposed schema are
            # copied unchanged. The report already warns about both.
            columns.append(_Column(target or source, source, values))
            continue

        normalized, currencies, column_warnings, failed_rows = (
            _normalize_column(source, values, field)
        )

        changed_rows.update(
            index
            for index, (original, value) in enumerate(zip(values, normalized))
            if value != original
        )
        unconverted_rows.update(failed_rows)

        columns.append(_Column(field.name, source, normalized))

        if any(currencies):
            columns.append(
                _Column(f"{field.name}_currency", source, currencies)
            )

        warnings += column_warnings

    names = _unique_names(columns)

    rows = [
        {
            name: column.values[index]
            for name, column in zip(names, columns)
        }
        for index in range(len(table.rows))
    ]

    return NormalizedTable(
        columns=names,
        rows=rows,
        warnings=warnings,
        rows_changed=len(changed_rows),
        rows_with_unconverted_values=len(unconverted_rows),
    )


def _normalize_column(
    source: str,
    values: list[str],
    field: NormalizedField,
) -> tuple[list[str], list[str], list[str], list[int]]:
    cleaned = [" ".join(value.split()) for value in values]
    distinct = list(dict.fromkeys(value for value in cleaned if value))

    convert, warnings = _converter(source, field, distinct)

    # Each distinct value is converted once, which matters for large files
    # where the same dates or categories repeat on many rows.
    converted = {value: convert(value) for value in distinct}

    normalized: list[str] = []
    currencies: list[str] = []
    failed_rows: list[int] = []

    for index, (original, value) in enumerate(zip(values, cleaned)):
        result = converted[value] if value else _Value("")

        if result is None:
            failed_rows.append(index)
            result = _Value(original)

        normalized.append(result.text)
        currencies.append(result.currency)

    if failed_rows:
        examples = [
            value
            for value in distinct
            if converted[value] is None
        ][:MAX_EXAMPLES]

        warnings.append(
            f"{len(failed_rows)} of {len(values)} values in '{source}' could "
            f"not be converted to {field.dtype} and were kept as they are, for "
            f"example {', '.join(repr(value) for value in examples)}."
        )

    return normalized, currencies, warnings, failed_rows


def _converter(
    source: str,
    field: NormalizedField,
    values: list[str],
) -> tuple[_Converter, list[str]]:
    if field.dtype == "integer":
        return (lambda value: _convert_number(value, integer=True)), []

    if field.dtype == "float":
        return (lambda value: _convert_number(value, integer=False)), []

    if field.dtype == "boolean":
        return _convert_boolean, []

    if field.dtype == "date":
        return _date_converter(source, values, date_only=True)

    if field.dtype == "datetime":
        return _date_converter(source, values, date_only=False)

    if field.dtype == "identifier":
        return _identifier_converter(source, field, values)

    if field.dtype == "person_name":
        return _person_name_converter(source, field, values)

    return (lambda value: _Value(_apply_case(value, field.text_case))), []


def _convert_number(value: str, integer: bool) -> _Value | None:
    amount, currency = _split_currency(value)
    number = _parse_number(amount)

    if number is None:
        return None

    if integer:
        if number != number.to_integral_value():
            return None

        return _Value(str(int(number)), currency)

    return _Value(format(number, "f"), currency)


def _split_currency(value: str) -> tuple[str, str]:
    match = _UNIT_BEFORE.fullmatch(value)

    if match is not None:
        return match["sign"] + match["amount"], _currency_code(match["unit"])

    match = _UNIT_AFTER.fullmatch(value)

    if match is not None:
        return match["amount"], _currency_code(match["unit"])

    return value, ""


def _currency_code(unit: str) -> str:
    return CURRENCY_CODES_BY_SYMBOL.get(unit, unit.upper())


def _parse_number(text: str) -> Decimal | None:
    sign = ""

    if text[:1] in ("+", "-"):
        sign = "-" if text[0] == "-" else ""
        text = text[1:].lstrip()

    text = _GROUP_SPACE.sub("", text)
    decimal_mark, group_mark = _number_marks(text)

    if decimal_mark is not None:
        whole, fraction = text.rsplit(decimal_mark, 1)
    else:
        whole, fraction = text, ""

    if group_mark is not None:
        groups = whole.split(group_mark)

        if not (
            1 <= len(groups[0]) <= 3
            and all(len(group) == 3 for group in groups[1:])
        ):
            return None

        whole = "".join(groups)

    # A value such as .5 has no whole part.
    if decimal_mark is not None and not whole:
        whole = "0"

    if not _DIGITS.fullmatch(whole):
        return None

    if fraction and not _DIGITS.fullmatch(fraction):
        return None

    return Decimal(f"{sign}{whole}.{fraction}" if fraction else sign + whole)


def _number_marks(text: str) -> tuple[str | None, str | None]:
    # Returns the decimal mark and the thousands separator of a number.
    dots = text.count(".")
    commas = text.count(",")

    if dots and commas:
        # The last one is the decimal mark, as in 1,234.50 or 1.234,50.
        if text.rfind(".") > text.rfind(","):
            return ".", ","

        return ",", "."

    if dots > 1:
        return None, "."

    if commas > 1:
        return None, ","

    if commas == 1:
        whole, fraction = text.split(",")

        # 1,234 is read as a thousand, but 3,5 and 0,125 as decimals.
        if len(fraction) == 3 and 1 <= len(whole) <= 3 and whole != "0":
            return None, ","

        return ",", None

    if dots == 1:
        return ".", None

    return None, None


def _identifier_converter(
    source: str,
    field: NormalizedField,
    values: list[str],
) -> tuple[_Converter, list[str]]:
    def keep(value: str) -> _Value:
        return _Value(_apply_case(value, field.text_case))

    matches = {value: _NUMBERED_ID.fullmatch(value) for value in values}

    # Letters inside or after the number, as in X7K9P2 or 1001A, are part of
    # the ID.
    if any(
        match is None and any(character.isdigit() for character in value)
        for value, match in matches.items()
    ):
        return keep, []

    numbered = {
        value: match
        for value, match in matches.items()
        if match is not None
    }

    letters = {match["letters"].casefold() for match in numbered.values()}

    # Different letters, as in HR-1001 and IT-1001, tell the IDs apart.
    if len(letters - {""}) > 1:
        return keep, []

    # For each number, one value for each way it is written, ignoring case
    # and symbols, so EMP-1000 and emp1000 are one way and 1000 another.
    ways: dict[str, dict[str, str]] = {}

    for value, match in numbered.items():
        ways.setdefault(match["number"], {}).setdefault(
            match["letters"].casefold(),
            value,
        )

    for written in ways.values():
        # Without the letters, emp-1000 and 1000 would become one ID,
        # though the file may mean two.
        if len(written) > 1:
            first, second = list(written.values())[:2]

            return keep, [
                f"Removing the letters from the IDs in '{source}' would make "
                f"{first!r} and {second!r} the same ID, so the IDs were kept "
                "as written."
            ]

    def convert(value: str) -> _Value | None:
        match = matches[value]

        # A value without a number, such as N/A, is not an ID.
        return None if match is None else _Value(match["number"])

    changed = [
        value
        for value, match in numbered.items()
        if value != match["number"]
    ]

    if not changed:
        return convert, []

    return convert, [
        f"Letters and symbols that do not tell the IDs apart were removed "
        f"from '{source}', for example {changed[0]!r} became "
        f"{numbered[changed[0]]['number']}."
    ]


def _person_name_converter(
    source: str,
    field: NormalizedField,
    values: list[str],
) -> tuple[_Converter, list[str]]:
    def convert(value: str) -> _Value | None:
        name = " ".join(_NAME_NUMBER.sub(" ", value).split())
        name = name.lstrip(_NAME_START).rstrip(_NAME_END)

        # A value that is only a number, such as 1001, is not a name.
        if not any(character.isalpha() for character in name):
            return None

        return _Value(_apply_case(name, field.text_case))

    with_numbers = [
        value
        for value in values
        if _NAME_NUMBER.search(value) and convert(value) is not None
    ]

    if not with_numbers:
        return convert, []

    example = with_numbers[0]

    return convert, [
        f"Numbers were removed from the names in '{source}', for example "
        f"{example!r} became {convert(example).text!r}."
    ]


def _convert_boolean(value: str) -> _Value | None:
    lowered = value.lower()

    if lowered in TRUE_VALUES:
        return _Value("true")

    if lowered in FALSE_VALUES:
        return _Value("false")

    return None


def _date_converter(
    source: str,
    values: list[str],
    date_only: bool,
) -> tuple[_Converter, list[str]]:
    parsed = {value: parse_date(value) for value in values}
    readable = {
        value: reading
        for value, reading in parsed.items()
        if reading is not None
    }

    # A date only one order can read, as 27/05/2024 or 12/31/2024, shows the
    # order of the column. The order with more of them is used for dates
    # such as 03/04/2024 that could be either, and day/month on a tie.
    day_month_only = [
        value
        for value, reading in readable.items()
        if reading.month_day is None
    ]
    month_day_only = [
        value
        for value, reading in readable.items()
        if reading.day_month is None
    ]
    either = [
        value
        for value, reading in readable.items()
        if None not in (reading.day_month, reading.month_day)
        and reading.day_month != reading.month_day
    ]
    day_first = len(day_month_only) >= len(month_day_only)

    def convert(value: str) -> _Value | None:
        reading = parsed[value]

        # A datetime needs a time. Adding 00:00 would make one up.
        if reading is None or (not date_only and reading.time_of_day is None):
            return None

        text = _format_date(_pick_date(reading, day_first))

        if date_only:
            return _Value(text)

        return _Value(f"{text} {reading.time_of_day:%H:%M:%S}")

    order = "day/month" if day_first else "month/day"
    warnings: list[str] = []

    if day_month_only and month_day_only:
        warning = (
            f"Dates in '{source}' mix day/month and month/day, for example "
            f"{day_month_only[0]!r} and {month_day_only[0]!r}. Each was "
            "read the only way it can be."
        )

        if either:
            warning += f" Dates that could be either were read as {order}."

        warnings.append(warning)
    elif either and not (day_month_only or month_day_only):
        warnings.append(
            f"Dates in '{source}' could be day/month or month/day. "
            f"They were read as {order}."
        )

    two_digit_years = [
        value
        for value, reading in readable.items()
        if reading.two_digit_year and convert(value) is not None
    ]

    if two_digit_years:
        example = two_digit_years[0]

        warnings.append(
            f"Two-digit years in '{source}' were read as years from "
            f"{LATEST_TWO_DIGIT_YEAR - 99} to {LATEST_TWO_DIGIT_YEAR}, for "
            f"example {example!r} as {convert(example).text}."
        )

    if date_only:
        # Midnight is often added by exports, so removing it loses nothing.
        with_times = [
            value
            for value, reading in readable.items()
            if reading.time_of_day not in (None, time())
        ]

        if with_times:
            warnings.append(
                f"Times in '{source}' were removed because the field is a "
                f"date, for example {with_times[0]!r}."
            )
    else:
        with_time_zones = [
            value
            for value, reading in readable.items()
            if reading.has_time_zone
        ]

        if with_time_zones:
            warnings.append(
                f"Time zones in '{source}' were removed and the times kept "
                f"as written, for example {with_time_zones[0]!r}."
            )

    return convert, warnings


def _pick_date(reading: ParsedDate, day_first: bool) -> date:
    if reading.day_month is None:
        return reading.month_day

    if reading.month_day is None or day_first:
        return reading.day_month

    return reading.month_day


def _format_date(day: date) -> str:
    # Written by hand, because strftime does not pad years before 1000 to
    # four digits on every platform.
    return f"{day.day:02d}.{day.month:02d}.{day.year:04d}"


def _apply_case(value: str, text_case: str) -> str:
    if text_case == "lower":
        return value.lower()

    if text_case == "upper":
        return value.upper()

    if text_case == "title":
        return _title_case(value)

    return value


def _title_case(value: str) -> str:
    # Unlike str.title(), a letter after an apostrophe or a digit is not
    # capitalized, so "don't" and "3rd" stay correct. "r&d" becomes "R&D".
    characters: list[str] = []
    previous = ""

    for character in value.lower():
        if character.isalpha() and not (
            previous.isalnum() or previous == "'"
        ):
            character = character.upper()

        characters.append(character)
        previous = character

    return "".join(characters)


def _unique_names(columns: list[_Column]) -> list[str]:
    names = [column.name for column in columns]

    # Two columns get the same name when they map to the same target. They
    # keep their source name in brackets so no column overwrites another.
    return [
        (
            f"{column.name} ({column.source})"
            if names.count(column.name) > 1
            else column.name
        )
        for column in columns
    ]
