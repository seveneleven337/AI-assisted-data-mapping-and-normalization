from dataclasses import dataclass, field


@dataclass(frozen=True)
class AIColumnRepresentation:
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
class AIRepresentation:
    table: dict[str, int]
    columns: list[AIColumnRepresentation]
    domain: str | None = None
    domain_knowledge: list[dict[str, object]] = field(
        default_factory=list
    )
    user_context: str | None = None