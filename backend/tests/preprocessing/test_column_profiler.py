from app.preprocessing.csv.models import CSVTable
from app.preprocessing.profiling.profiler import ColumnProfiler


def test_profile_integer_column() -> None:
    table = CSVTable(
        columns=["age"],
        rows=[
            {"age": "20"},
            {"age": "30"},
            {"age": "40"},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    profile = profiles[0]

    assert profile.name == "age"
    assert profile.position == 0
    assert profile.dtype == "integer"
    assert profile.null_count == 0
    assert profile.null_ratio == 0.0
    assert profile.non_null_count == 3
    assert profile.unique_count == 3
    assert profile.unique_ratio == 1.0
    assert profile.sample_values == ["20", "30", "40"]
    assert profile.numeric_stats == {
        "min": 20.0,
        "max": 40.0,
        "mean": 30.0,
    }


def test_profile_string_column() -> None:
    table = CSVTable(
        columns=["name"],
        rows=[
            {"name": "Alice"},
            {"name": "Bob"},
            {"name": "Alice"},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    profile = profiles[0]

    assert profile.dtype == "string"
    assert profile.unique_count == 2
    assert profile.unique_ratio == 2 / 3
    assert profile.string_stats == {
        "min_length": 3.0,
        "max_length": 5.0,
        "mean_length": 13 / 3,
    }


def test_profile_null_values() -> None:
    table = CSVTable(
        columns=["age"],
        rows=[
            {"age": "20"},
            {"age": ""},
            {"age": "40"},
            {"age": ""},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    profile = profiles[0]

    assert profile.dtype == "integer"
    assert profile.null_count == 2
    assert profile.null_ratio == 0.5
    assert profile.non_null_count == 2
    assert profile.unique_count == 2
    assert profile.unique_ratio == 1.0


def test_profile_boolean_column() -> None:
    table = CSVTable(
        columns=["active"],
        rows=[
            {"active": "true"},
            {"active": "false"},
            {"active": "true"},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    profile = profiles[0]

    assert profile.dtype == "boolean"
    assert profile.unique_count == 2
    assert profile.unique_ratio == 2 / 3


def test_profile_float_column() -> None:
    table = CSVTable(
        columns=["price"],
        rows=[
            {"price": "10.5"},
            {"price": "20.5"},
            {"price": "30.5"},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    profile = profiles[0]

    assert profile.dtype == "float"
    assert profile.numeric_stats == {
        "min": 10.5,
        "max": 30.5,
        "mean": 20.5,
    }


def test_profile_multiple_columns() -> None:
    table = CSVTable(
        columns=["name", "age"],
        rows=[
            {"name": "Alice", "age": "20"},
            {"name": "Bob", "age": "30"},
        ],
    )

    profiles = ColumnProfiler().profile(table)

    assert len(profiles) == 2
    assert profiles[0].name == "name"
    assert profiles[0].position == 0
    assert profiles[1].name == "age"
    assert profiles[1].position == 1


def test_profile_empty_table() -> None:
    table = CSVTable(
        columns=["name", "age"],
        rows=[],
    )

    profiles = ColumnProfiler().profile(table)

    assert len(profiles) == 2

    assert profiles[0].dtype == "string"
    assert profiles[0].null_count == 0
    assert profiles[0].unique_count == 0
    assert profiles[0].string_stats is None

    assert profiles[1].dtype == "string"
    assert profiles[1].null_count == 0
    assert profiles[1].unique_count == 0
    assert profiles[1].string_stats is None


def test_profile_custom_sample_size() -> None:
    table = CSVTable(
        columns=["name"],
        rows=[
            {"name": "Alice"},
            {"name": "Bob"},
            {"name": "Charlie"},
            {"name": "David"},
        ],
    )

    profiles = ColumnProfiler(sample_size=2).profile(table)

    assert profiles[0].sample_values == ["Alice", "Bob"]


def test_profile_rejects_invalid_sample_size() -> None:
    try:
        ColumnProfiler(sample_size=0)
        assert False
    except ValueError as exc:
        assert str(exc) == "sample_size must be greater than zero."
