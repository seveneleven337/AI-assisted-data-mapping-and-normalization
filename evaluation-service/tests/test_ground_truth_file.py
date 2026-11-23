from pathlib import Path

import pytest

from app.services.common import build_categories, build_truth
from app.services.ground_truth_file import MAX_BYTES, parse_ground_truth_file

FORMAT_BASE = "source,A,B\naccepted_names,a,b\ncategory,easy,easy\nformat,integer,closed:x|y\n"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ground_truth_file_hr_001.csv"
BASE = "source,A,B\naccepted_names,a|x,b\ncategory,easy,hard\n"


def parse(text: str):
    return parse_ground_truth_file(text.encode("utf-8"))


def test_real_fixture_loads():
    gt = parse_ground_truth_file(FIXTURE.read_bytes())
    assert gt.columns == ["employee_id", "full_name", "job_title", "department",
                          "salary", "hire_date", "employment_status"]
    assert len(gt.rows) == 100
    assert gt.rows[0]["job_title"] == "Financial Analyst"
    assert build_truth(gt.items)["Role"] == {"job_title", "role", "job_role", "position"}
    assert build_categories(gt.items)["Role"] == "synonym"


def test_mapping_only_file_is_valid():
    gt = parse(BASE)
    assert gt.columns == ["a", "b"] and gt.rows == []


def test_values_are_keyed_by_canonical_name():
    gt = parse(BASE + "value,1,2\nvalue,3,4\n")
    assert gt.rows == [{"a": "1", "b": "2"}, {"a": "3", "b": "4"}]


def test_bom_semicolons_and_excel_padding():
    gt = parse("\ufeffsource;A;B;;\naccepted_names;a|x;b;;\ncategory;easy;hard;;\nvalue;1;2;;\n")
    assert gt.columns == ["a", "b"] and gt.rows == [{"a": "1", "b": "2"}]


def test_labels_are_case_insensitive_and_aliases_are_trimmed():
    gt = parse(" SOURCE ,A,B\nAccepted_Names, a | x ,b\nCategory,easy,hard\nVALUE,1,2\n")
    assert gt.items[0].ground_truth_schema_field == "a|x"


def test_short_value_row_is_padded():
    assert parse(BASE + "value,1\n").rows == [{"a": "1", "b": ""}]


@pytest.mark.parametrize("text,message", [
    ("accepted_names,a,b\nsource,A,B\ncategory,easy,hard\n", "row 1 must start with 'source'"),
    ("source,A,B\naccepted_names,a,b\n", "at least 3 metadata rows"),
    ("source\naccepted_names\ncategory\n", "no data columns"),
    (BASE.replace("a|x", "a|"), "empty alias"),
    (BASE.replace("a|x", "a|a"), "duplicate accepted name"),
    (BASE.replace("easy", ""), "category is empty"),
    (BASE.replace("A,B", "A,A"), "appears twice"),
    (BASE.replace("a|x,b", "a,a"), "more than one column"),
    (BASE + "row,1,2\n", "must start with 'value'"),
    (BASE + "value,1,2,3\n", "more cells than"),
    ("", "empty"),
])
def test_bad_files_are_rejected(text, message):
    with pytest.raises(ValueError, match=message):
        parse(text)


def test_non_utf8_is_rejected():
    with pytest.raises(ValueError, match="UTF-8"):
        parse_ground_truth_file(BASE.encode() + "value,é,1\n".encode("latin-1"))


def test_oversized_file_is_rejected():
    with pytest.raises(ValueError, match="larger than"):
        parse_ground_truth_file(b"x" * (MAX_BYTES + 1))


def test_format_row_is_parsed():
    gt = parse(FORMAT_BASE + "value,1,x\n")
    assert gt.formats == {"A": "integer", "B": "closed:x|y"}
    assert gt.rows == [{"a": "1", "b": "x"}]


def test_format_row_is_optional():
    assert parse(BASE).formats == {}


def test_none_and_empty_specs_are_not_checked():
    assert parse("source,A,B\naccepted_names,a,b\ncategory,easy,easy\nformat,integer,none\n").formats == {"A": "integer"}
    assert parse("source,A,B\naccepted_names,a,b\ncategory,easy,easy\nformat,integer,\n").formats == {"A": "integer"}


def test_closed_can_learn_from_value_rows():
    gt = parse("source,A\naccepted_names,a\ncategory,easy\nformat,closed\nvalue,x\nvalue,y\n")
    assert gt.formats == {"A": "closed"}


@pytest.mark.parametrize("text,message", [
    ("source,A\naccepted_names,a\ncategory,easy\nformat,banana\n", "column 'A': unknown format"),
    ("source,A\naccepted_names,a\ncategory,easy\nformat,closed\n", "needs value rows"),
    (FORMAT_BASE + "value,1,x\nformat,integer,integer\n", "must start with 'value'"),
])
def test_bad_format_rows_are_rejected(text, message):
    with pytest.raises(ValueError, match=message):
        parse(text)