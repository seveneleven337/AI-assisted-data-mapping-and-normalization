import re
from dataclasses import dataclass, field
from datetime import date

PLACEHOLDERS = {"n/a", "na", "null", "none", "unknown", "nan", "not recorded", "-", "--"}
DATE_TOKENS = {"dd": r"(?P<d>\d{2})", "mm": r"(?P<m>\d{2})", "yyyy": r"(?P<y>\d{4})"}
MAX_ACRONYM_LETTERS = 4


@dataclass(frozen=True)
class FormatRule:
    kind: str                                   # integer | date | closed | proper_case
    spec: str
    pattern: re.Pattern | None = None           # date
    allowed: frozenset = frozenset()            # closed
    lexicon: dict = field(default_factory=dict)  # proper_case: casefolded word -> ground truth form


def _words(value: str) -> list[str]:
    tokens = (t.strip(".,;:()\"'") for t in re.split(r"[\s\-]+", value))
    return [t for t in tokens if t]


def _date_pattern(layout: str) -> re.Pattern:
    parts = re.split(r"(dd|mm|yyyy)", layout.lower())
    if sorted(p for p in parts if p in DATE_TOKENS) != ["dd", "mm", "yyyy"]:
        raise ValueError(f"date layout '{layout}' must contain dd, mm and yyyy once each")
    return re.compile("".join(DATE_TOKENS.get(p) or re.escape(p) for p in parts))


def parse_format_rule(spec: str, ground_truth_values: list[str]) -> FormatRule:
    """Build a rule from a format cell. Raises ValueError with a readable message."""
    kind, _, arg = spec.partition(":")
    kind, arg = kind.strip().casefold(), arg.strip()

    if kind == "integer" and not arg:
        return FormatRule("integer", spec)
    if kind == "date" and arg:
        return FormatRule("date", spec, pattern=_date_pattern(arg))
    if kind == "closed":
        allowed = ([a.strip() for a in arg.split("|")] if arg
                   else sorted({v.strip() for v in ground_truth_values if v.strip()}))
        if not allowed or not all(allowed):
            raise ValueError("'closed' needs value rows to learn the set from, "
                             "or an inline list such as closed:Active|On Leave")
        return FormatRule("closed", spec, allowed=frozenset(allowed))
    if kind == "proper_case" and not arg:
        lexicon: dict[str, str] = {}
        for value in ground_truth_values:
            for word in _words(value):
                lexicon.setdefault(word.casefold(), word)
        return FormatRule("proper_case", spec, lexicon=lexicon)
    raise ValueError(f"unknown format '{spec}' "
                     "(use integer, date:dd.mm.yyyy, closed, closed:A|B, proper_case or none)")


def _word_error(word: str, lexicon: dict) -> str | None:
    letters = [c for c in word if c.isalpha()]
    if not letters:
        return None
    known = lexicon.get(word.casefold())
    if known is not None:
        return None if word == known else "casing"
    if not letters[0].isupper():
        return "casing"
    if len(letters) > MAX_ACRONYM_LETTERS and all(c.isupper() for c in letters):
        return "casing"
    return None


def check_value(rule: FormatRule, raw) -> str | None:
    """None when the value conforms, otherwise an error code."""
    value = "" if raw is None else str(raw)
    if not value.strip():
        return "empty"
    if value != " ".join(value.split()):
        return "whitespace"
    if value.casefold() in PLACEHOLDERS:
        return "placeholder"

    if rule.kind == "integer":
        return None if value.isascii() and value.isdigit() else "not_integer"
    if rule.kind == "date":
        m = rule.pattern.fullmatch(value)
        if not m:
            return "wrong_date_format"
        try:
            date(int(m["y"]), int(m["m"]), int(m["d"]))
        except ValueError:
            return "invalid_date"
        return None
    if rule.kind == "closed":
        if value in rule.allowed:
            return None
        return "casing" if value.casefold() in {a.casefold() for a in rule.allowed} else "not_in_set"
    if rule.kind == "proper_case":
        return "casing" if any(_word_error(w, rule.lexicon) for w in _words(value)) else None
    raise ValueError(f"unknown rule kind {rule.kind!r}")