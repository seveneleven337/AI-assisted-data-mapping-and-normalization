from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColumnRepresentation:
    name: str
    position: int
    dtype: str
    null_ratio: float
    unique_ratio: float
    sample_values: list[str] = field(default_factory=list)
    detected_patterns: list[str] = field(default_factory=list)
    numeric_stats: dict[str, float] | None = None
    string_stats: dict[str, float] | None = None


@dataclass(frozen=True)
class TableRepresentation:
    row_count: int
    column_count: int
    columns: list[ColumnRepresentation]