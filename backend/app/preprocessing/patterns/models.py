from dataclasses import dataclass, field


@dataclass(frozen=True)
class PatternMatch:
    pattern: str
    match_ratio: float


@dataclass(frozen=True)
class ColumnPatterns:
    column_name: str
    patterns: list[PatternMatch] = field(default_factory=list)