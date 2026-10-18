import re
from datetime import datetime

from app.preprocessing.csv.models import CSVTable
from app.preprocessing.patterns.models import ColumnPatterns, PatternMatch


class PatternDetector:
    """Detect observable patterns in column values."""

    MIN_MATCH_RATIO = 0.8

    EMAIL_PATTERN = re.compile(
        r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    URL_PATTERN = re.compile(
        r"^https?://[^\s]+$",
        re.IGNORECASE,
    )

    UUID_PATTERN = re.compile(
        r"^[0-9a-f]{8}-"
        r"[0-9a-f]{4}-"
        r"[1-5][0-9a-f]{3}-"
        r"[89ab][0-9a-f]{3}-"
        r"[0-9a-f]{12}$",
        re.IGNORECASE,
    )

    PHONE_PATTERN = re.compile(
        r"^\+?[0-9][0-9\s().-]{6,}$"
    )

    PERCENTAGE_PATTERN = re.compile(
        r"^[+-]?\d+(?:[.,]\d+)?\s?%$"
    )

    # Amounts such as 3200, 3,200.50, 1.234,50 or 1 000 000.
    CURRENCY_AMOUNT = r"[+-]?\d+(?:[,.\s]\d{3})*(?:[.,]\d+)?"

    CURRENCY_UNIT = (
        r"(?:[$€£¥₹]"
        r"|USD|EUR|GBP|JPY|CNY|INR|SEK|NOK|DKK|CHF|CAD|AUD)"
    )

    # A plain number is not a currency; a symbol or code is required.
    CURRENCY_PATTERN = re.compile(
        rf"^(?:[+-]?{CURRENCY_UNIT}\s?{CURRENCY_AMOUNT}"
        rf"|{CURRENCY_AMOUNT}\s?{CURRENCY_UNIT})$",
        re.IGNORECASE,
    )

    # 0/1 and t/f are excluded: they are easily confused with counts
    # and single-letter codes such as M/F.
    BOOLEAN_VALUES = frozenset(
        {"true", "false", "yes", "no", "y", "n"}
    )

    DATE_FORMATS = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
    )

    DATETIME_FORMATS = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M",
    )

    def detect(self, table: CSVTable) -> list[ColumnPatterns]:
        results: list[ColumnPatterns] = []

        for column in table.columns:
            values = [
                row.get(column, "").strip()
                for row in table.rows
            ]

            non_empty_values = [
                value for value in values
                if value
            ]

            results.append(
                self._detect_column_patterns(
                    column_name=column,
                    values=non_empty_values,
                )
            )

        return results

    def _detect_column_patterns(
        self,
        column_name: str,
        values: list[str],
    ) -> ColumnPatterns:
        if not values:
            return ColumnPatterns(
                column_name=column_name,
            )

        detectors = (
            ("email", self._is_email),
            ("url", self._is_url),
            ("uuid", self._is_uuid),
            ("phone", self._is_phone),
            ("percentage", self._is_percentage),
            ("currency", self._is_currency),
            ("boolean", self._is_boolean),
            ("date", self._is_date),
            ("datetime", self._is_datetime),
        )

        matches: list[PatternMatch] = []

        for pattern_name, detector in detectors:
            matched_count = sum(
                1 for value in values
                if detector(value)
            )

            match_ratio = matched_count / len(values)

            if match_ratio >= self.MIN_MATCH_RATIO:
                matches.append(
                    PatternMatch(
                        pattern=pattern_name,
                        match_ratio=match_ratio,
                    )
                )

        return ColumnPatterns(
            column_name=column_name,
            patterns=matches,
        )

    @classmethod
    def _is_email(cls, value: str) -> bool:
        return bool(cls.EMAIL_PATTERN.fullmatch(value))

    @classmethod
    def _is_url(cls, value: str) -> bool:
        return bool(cls.URL_PATTERN.fullmatch(value))

    @classmethod
    def _is_uuid(cls, value: str) -> bool:
        return bool(cls.UUID_PATTERN.fullmatch(value))

    @classmethod
    def _is_phone(cls, value: str) -> bool:
        if cls._is_date(value) or cls._is_datetime(value):
            return False

        digits = sum(character.isdigit() for character in value)

        return (
            digits >= 7
            and bool(cls.PHONE_PATTERN.fullmatch(value))
        )

    @classmethod
    def _is_percentage(cls, value: str) -> bool:
        return bool(cls.PERCENTAGE_PATTERN.fullmatch(value))

    @classmethod
    def _is_currency(cls, value: str) -> bool:
        return bool(cls.CURRENCY_PATTERN.fullmatch(value))

    @classmethod
    def _is_boolean(cls, value: str) -> bool:
        return value.lower() in cls.BOOLEAN_VALUES

    @classmethod
    def _is_date(cls, value: str) -> bool:
        return cls._matches_datetime_format(
            value,
            cls.DATE_FORMATS,
        )

    @classmethod
    def _is_datetime(cls, value: str) -> bool:
        return cls._matches_datetime_format(
            value,
            cls.DATETIME_FORMATS,
        )

    @staticmethod
    def _matches_datetime_format(
        value: str,
        formats: tuple[str, ...],
    ) -> bool:
        for date_format in formats:
            try:
                datetime.strptime(value, date_format)
                return True
            except ValueError:
                continue

        return False