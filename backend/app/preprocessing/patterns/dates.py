"""
Reads dates the way people and programs write them, for example 27.05.2024,
5/27/24, 2024-05-27T14:30:00Z, 27 May 2024, May 1st, 2024 and
27. toukokuuta 2024.

`parse_date` reads one value without choosing its order. A numeric date such
as 03/04/2024 can be day/month or month/day, so both readings are returned and
the normalizer chooses one order for the whole column. The pattern detector
uses the same function, so a column is only detected as dates when the
normalizer can read them.

What is read:
- Numeric dates with the same /, . or - between all parts: year first
  (2024-05-27), or day and month first with a four- or two-digit year
  (27.5.2024, 5/27/24).
- Month names in English and Finnish, before or after the day: 27 May 2024,
  May 27, 2024, 27-May-24, 27th of May 2024, 27. toukokuuta 2024.
- A weekday before the date (Mon, 27 May 2024, ma 27.5.2024) and the
  apostrophe Excel puts before text ('27.05.2024).
- A time after the date, after a space or T, with : or . and with or without
  seconds (14:30, 14.30.15, klo 14.30), on a 12-hour clock (2:30 PM), with
  fractions of a second (dropped) and with a time zone (Z, UTC, +03:00).
"""

import re
from dataclasses import dataclass, replace
from datetime import date, time


# Two-digit years are read as the year in the 100 years that end here, like
# Excel does: 24 is 2024 and 30 is 1930.
LATEST_TWO_DIGIT_YEAR = 2029

_MONTH_NAMES = (
    ("january", "jan", "tammikuu"),
    ("february", "feb", "helmikuu"),
    ("march", "mar", "maaliskuu"),
    ("april", "apr", "huhtikuu"),
    ("may", "toukokuu"),
    ("june", "jun", "kesäkuu"),
    ("july", "jul", "heinäkuu"),
    ("august", "aug", "elokuu"),
    ("september", "sep", "sept", "syyskuu"),
    ("october", "oct", "lokakuu"),
    ("november", "nov", "marraskuu"),
    ("december", "dec", "joulukuu"),
)

# Finnish dates use the partitive form, as in 27. toukokuuta 2024.
_MONTHS = {
    form: number
    for number, names in enumerate(_MONTH_NAMES, start=1)
    for name in names
    for form in ((name, f"{name}ta") if name.endswith("kuu") else (name,))
}

_WEEKDAYS = (
    "monday", "mon", "tuesday", "tues", "tue", "wednesday", "wed",
    "thursday", "thurs", "thur", "thu", "friday", "fri", "saturday", "sat",
    "sunday", "sun", "maanantai", "tiistai", "keskiviikko", "torstai",
    "perjantai", "lauantai", "sunnuntai", "ma", "ti", "ke", "to", "pe", "la",
    "su",
)

_WEEKDAY = re.compile(rf"(?:{'|'.join(_WEEKDAYS)})\.?,?\s+")

# The same separator between all parts, so 27/05-2024 is not read.
_NUMERIC_DATE = re.compile(
    r"(\d{1,4})\s*([./-])\s*(\d{1,2})\s*\2\s*(\d{1,4})"
)

_ORDINAL = re.compile(r"(?<=\d)(?:st|nd|rd|th)\b")
_NAMED_SEPARATOR = re.compile(r"[\s,./'’-]+")

_TIME = re.compile(
    r"(?:(?<=\d)t|\s+(?:klo\s+)?)"
    r"(?P<hour>\d{1,2})[:.](?P<minute>\d{2})"
    r"(?:[:.](?P<second>\d{2})(?:[.,]\d+)?)?"
    r"(?:\s*(?P<meridiem>[ap])\.?m\.?)?"
    r"(?:\s*(?P<zone>z|utc|gmt|[+-]\d{2}(?::?\d{2})?))?$"
)


@dataclass(frozen=True)
class ParsedDate:
    # The date read with the day first and with the month first. Both are
    # the same when the order is clear, as in 2024-05-27 or 27 May 2024. One
    # is None when only one order gives a real date, as in 27/05/2024.
    day_month: date | None
    month_day: date | None
    two_digit_year: bool = False
    # None when the value has no time.
    time_of_day: time | None = None
    has_time_zone: bool = False


def parse_date(value: str) -> ParsedDate | None:
    text = value.strip().removeprefix("'").strip().lower()
    match = _TIME.search(text)

    if match is not None:
        parsed = _parse_day(text[: match.start()])
        time_of_day = _parse_time(match)

        if parsed is not None and time_of_day is not None:
            return replace(
                parsed,
                time_of_day=time_of_day,
                has_time_zone=match["zone"] is not None,
            )

    # No time, or what looked like one is part of the date, as 12.05.24 is
    # in "pe 12.05.24".
    return _parse_day(text)


def _parse_day(text: str) -> ParsedDate | None:
    weekday = _WEEKDAY.match(text)

    if weekday is not None:
        text = text[weekday.end():]

    text = text.strip(" ,.")
    match = _NUMERIC_DATE.fullmatch(text)

    if match is not None:
        return _numeric_date(*match.group(1, 3, 4))

    return _named_date(text)


def _numeric_date(first: str, middle: str, last: str) -> ParsedDate | None:
    if len(first) == 4 and len(last) <= 2:
        # Year first, as in 2024-05-27. Year/day/month is not used.
        return _clear_date(_date(int(first), int(middle), int(last)))

    if len(first) > 2 or len(last) not in (2, 4):
        return None

    year = _year(last)
    day_month = _date(year, int(middle), int(first))
    month_day = _date(year, int(first), int(middle))

    if day_month is None and month_day is None:
        return None

    return ParsedDate(
        day_month=day_month,
        month_day=month_day,
        two_digit_year=len(last) == 2,
    )


def _named_date(text: str) -> ParsedDate | None:
    tokens = [
        token
        for token in _NAMED_SEPARATOR.split(_ORDINAL.sub("", text))
        if token and token != "of"
    ]

    months = [
        index
        for index, token in enumerate(tokens)
        if token in _MONTHS
    ]

    if len(tokens) != 3 or len(months) != 1:
        return None

    month = months[0]
    first, second = (
        token
        for index, token in enumerate(tokens)
        if index != month
    )

    if not (first.isdecimal() and second.isdecimal()):
        return None

    if month < 2 and len(first) <= 2 and len(second) in (2, 4):
        # 27 May 2024 or May 27, 2024.
        day, year = first, second
    elif month == 1 and len(first) == 4 and len(second) <= 2:
        # 2024 May 27.
        year, day = first, second
    else:
        return None

    return _clear_date(
        _date(_year(year), _MONTHS[tokens[month]], int(day)),
        two_digit_year=len(year) == 2,
    )


def _parse_time(match: re.Match[str]) -> time | None:
    hour = int(match["hour"])

    if match["meridiem"] is not None:
        # 12 AM is midnight and 12 PM is noon.
        if not 1 <= hour <= 12:
            return None

        hour = hour % 12 + (12 if match["meridiem"] == "p" else 0)

    try:
        return time(hour, int(match["minute"]), int(match["second"] or 0))
    except ValueError:
        return None


def _clear_date(
    day: date | None,
    two_digit_year: bool = False,
) -> ParsedDate | None:
    if day is None:
        return None

    return ParsedDate(
        day_month=day,
        month_day=day,
        two_digit_year=two_digit_year,
    )


def _date(year: int, month: int, day: int) -> date | None:
    # None for days that do not exist, such as 31.02.2024 or 29.02.2023.
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _year(text: str) -> int:
    year = int(text)

    if len(text) == 2:
        year += LATEST_TWO_DIGIT_YEAR // 100 * 100

        if year > LATEST_TWO_DIGIT_YEAR:
            year -= 100

    return year
