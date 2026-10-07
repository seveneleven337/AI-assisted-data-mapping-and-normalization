# This module analyzes the observable characteristics of each column in a
# CSVTable without attempting to infer its semantic meaning.
#
# The profiler considers:
# - Column name and position.
# - Observable data type.
# - Null and non-null values.
# - Null ratio.
# - Number and ratio of unique values.
# - Representative sample values.
# - Basic numeric statistics for numeric columns.
# - Basic string-length statistics for string columns.

from app.preprocessing.csv.models import CSVTable
from app.preprocessing.profiling.models import ColumnProfile


class ColumnProfiler:
    def __init__(self, sample_size: int = 5) -> None:
        if sample_size <= 0:
            raise ValueError("sample_size must be greater than zero.")

        self.sample_size = sample_size

    def profile(self, table: CSVTable) -> list[ColumnProfile]:
        profiles: list[ColumnProfile] = []

        for position, column in enumerate(table.columns):
            values = [row.get(column, "") for row in table.rows]

            profiles.append(
                self._profile_column(
                    name=column,
                    position=position,
                    values=values,
                )
            )

        return profiles

    def _profile_column(
        self,
        name: str,
        position: int,
        values: list[str],
    ) -> ColumnProfile:
        null_count = sum(
            1 for value in values if self._is_null(value)
        )

        non_null_values = [
            value for value in values
            if not self._is_null(value)
        ]

        non_null_count = len(non_null_values)
        total_count = len(values)

        null_ratio = (
            null_count / total_count
            if total_count > 0
            else 0.0
        )

        unique_values = set(non_null_values)
        unique_count = len(unique_values)

        unique_ratio = (
            unique_count / non_null_count
            if non_null_count > 0
            else 0.0
        )

        dtype = self._infer_dtype(non_null_values)

        numeric_stats = None
        if dtype in {"integer", "float"} and non_null_values:
            numeric_stats = self._build_numeric_stats(
                non_null_values
            )

        string_stats = None
        if dtype == "string" and non_null_values:
            string_stats = self._build_string_stats(
                non_null_values
            )

        return ColumnProfile(
            name=name,
            position=position,
            dtype=dtype,
            null_count=null_count,
            null_ratio=null_ratio,
            non_null_count=non_null_count,
            unique_count=unique_count,
            unique_ratio=unique_ratio,
            sample_values=non_null_values[: self.sample_size],
            numeric_stats=numeric_stats,
            string_stats=string_stats,
        )

    @staticmethod
    def _is_null(value: str) -> bool:
        return value.strip() == ""

    @staticmethod
    def _infer_dtype(values: list[str]) -> str:
        if not values:
            return "string"

        if all(
            value.strip().lower() in {"true", "false"}
            for value in values
        ):
            return "boolean"

        if all(
            ColumnProfiler._is_integer(value)
            for value in values
        ):
            return "integer"

        if all(
            ColumnProfiler._is_float(value)
            for value in values
        ):
            return "float"

        return "string"

    @staticmethod
    def _is_integer(value: str) -> bool:
        try:
            int(value.strip())
            return True
        except ValueError:
            return False

    @staticmethod
    def _is_float(value: str) -> bool:
        try:
            float(value.strip())
            return True
        except ValueError:
            return False

    @staticmethod
    def _build_numeric_stats(
        values: list[str],
    ) -> dict[str, float]:
        numbers = [
            float(value.strip())
            for value in values
        ]

        return {
            "min": min(numbers),
            "max": max(numbers),
            "mean": sum(numbers) / len(numbers),
        }

    @staticmethod
    def _build_string_stats(
        values: list[str],
    ) -> dict[str, float]:
        lengths = [len(value) for value in values]

        return {
            "min_length": float(min(lengths)),
            "max_length": float(max(lengths)),
            "mean_length": sum(lengths) / len(lengths),
        }
