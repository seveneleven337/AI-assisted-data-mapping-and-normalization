import pytest

from app.services.format_rules import check_value, parse_format_rule


def rule(spec, values=()):
    return parse_format_rule(spec, list(values))


@pytest.mark.parametrize("value,expected", [
    ("1000", None), ("0042", None), ("EMP-1000", "not_integer"), ("1000.0", "not_integer"),
    ("-5", "not_integer"), ("6959 EUR", "not_integer"), ("", "empty"), ("  ", "empty"),
    (None, "empty"), (" 1000", "whitespace"), ("N/A", "placeholder"), (1000, None),
])
def test_integer(value, expected):
    assert check_value(rule("integer"), value) == expected


@pytest.mark.parametrize("value,expected", [
    ("24.03.2021", None), ("29.02.2024", None), ("2021-09-20", "wrong_date_format"),
    ("23-03-2020", "wrong_date_format"), ("1.5.2024", "wrong_date_format"),
    ("31.02.2024", "invalid_date"), ("29.02.2023", "invalid_date"),
])
def test_date(value, expected):
    assert check_value(rule("date:dd.mm.yyyy"), value) == expected


def test_other_date_layout():
    assert check_value(rule("date:yyyy-mm-dd"), "2024-05-27") is None
    assert check_value(rule("date:yyyy-mm-dd"), "27.05.2024") == "wrong_date_format"


@pytest.mark.parametrize("value,expected", [
    ("Active", None), ("active", "casing"), ("ACTIVE", "casing"), ("On leave", "casing"),
    ("Working", "not_in_set"), ("Former Employee", "not_in_set"),
])
def test_closed_inline(value, expected):
    assert check_value(rule("closed:Active|On Leave|Terminated"), value) == expected


def test_closed_learns_the_set_from_values():
    r = rule("closed", ["Active", "On Leave", "Active"])
    assert check_value(r, "On Leave") is None and check_value(r, "Terminated") == "not_in_set"


GT_WORDS = ["HR Specialist", "Financial Analyst", "Matti Meikäläinen", "R&D"]


@pytest.mark.parametrize("value,expected", [
    ("HR Specialist", None), ("Hr Specialist", "casing"), ("hr specialist", "casing"),
    ("FINANCIAL ANALYST", "casing"), ("Sales Representative", None), ("sales manager", "casing"),
    ("M. Meikäläinen", None), ("Koskinen, Anna", None), ("Tuotekehitysosasto", None),
    ("Hrm", None), ("ACCOUNTING", "casing"), ("R&D", None), ("r&d", "casing"),
    ("Marketing-Manager", None),
])
def test_proper_case(value, expected):
    assert check_value(rule("proper_case", GT_WORDS), value) == expected


def test_spec_is_case_insensitive():
    assert check_value(rule("INTEGER"), "5") is None


@pytest.mark.parametrize("spec,message", [
    ("banana", "unknown format"), ("integer:5", "unknown format"), ("date", "unknown format"),
    ("date:dd.mm", "must contain dd, mm and yyyy"), ("closed", "needs value rows"),
])
def test_bad_specs_are_rejected(spec, message):
    with pytest.raises(ValueError, match=message):
        rule(spec)