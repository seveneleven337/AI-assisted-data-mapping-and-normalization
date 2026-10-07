from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColumnProfile:
    name: str
    position: int
    dtype: str
    null_count: int
    null_ratio: float
    non_null_count: int
    unique_count: int
    unique_ratio: float
    sample_values: list[str] = field(default_factory=list)
    numeric_stats: dict[str, float] | None = None
    string_stats: dict[str, float] | None = None