from app.preprocessing.patterns.models import ColumnPatterns
from app.preprocessing.profiling.models import ColumnProfile
from app.preprocessing.representation.models import (
    ColumnRepresentation,
    TableRepresentation,
)


class TableRepresentationBuilder:
    def build(
        self,
        profiles: list[ColumnProfile],
        patterns: list[ColumnPatterns],
        row_count: int,
    ) -> TableRepresentation:
        if len(profiles) != len(patterns):
            raise ValueError(
                "Profiles and patterns must contain the same number "
                "of columns."
            )

        pattern_by_column = {
            item.column_name: item
            for item in patterns
        }

        columns: list[ColumnRepresentation] = []

        for profile in profiles:
            column_patterns = pattern_by_column.get(
                profile.name
            )

            detected_patterns = []

            if column_patterns is not None:
                detected_patterns = [
                    match.pattern
                    for match in column_patterns.patterns
                ]

            columns.append(
                ColumnRepresentation(
                    name=profile.name,
                    position=profile.position,
                    dtype=profile.dtype,
                    null_ratio=profile.null_ratio,
                    unique_ratio=profile.unique_ratio,
                    sample_values=profile.sample_values,
                    detected_patterns=detected_patterns,
                    numeric_stats=profile.numeric_stats,
                    string_stats=profile.string_stats,
                )
            )

        return TableRepresentation(
            row_count=row_count,
            column_count=len(columns),
            columns=columns,
        )