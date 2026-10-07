from dataclasses import dataclass


@dataclass(frozen=True)
class CSVTable:
    columns: list[str]
    rows: list[dict[str, str]]