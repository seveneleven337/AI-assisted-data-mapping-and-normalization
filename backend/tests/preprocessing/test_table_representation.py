from app.preprocessing.patterns.models import (
    ColumnPatterns,
    PatternMatch,
)
from app.preprocessing.profiling.models import ColumnProfile
from app.preprocessing.representation.builder import (
    TableRepresentationBuilder,
)


def test_build_table_representation() -> None:
    profiles = [
        ColumnProfile(
            name="email",
            position=0,
            dtype="string",
            null_count=0,
            null_ratio=0.0,
            non_null_count=2,
            unique_count=2,
            unique_ratio=1.0,
            sample_values=[
                "alice@example.com",
                "bob@example.com",
            ],
            string_stats={
                "min_length": 15.0,
                "max_length": 17.0,
                "mean_length": 16.0,
            },
        ),
        ColumnProfile(
            name="age",
            position=1,
            dtype="integer",
            null_count=0,
            null_ratio=0.0,
            non_null_count=2,
            unique_count=2,
            unique_ratio=1.0,
            sample_values=["20", "30"],
            numeric_stats={
                "min": 20.0,
                "max": 30.0,
                "mean": 25.0,
            },
        ),
    ]

    patterns = [
        ColumnPatterns(
            column_name="email",
            patterns=[
                PatternMatch(
                    pattern="email",
                    match_ratio=1.0,
                )
            ],
        ),
        ColumnPatterns(
            column_name="age",
        ),
    ]

    representation = TableRepresentationBuilder().build(
        profiles=profiles,
        patterns=patterns,
        row_count=2,
    )

    assert representation.row_count == 2
    assert representation.column_count == 2

    assert representation.columns[0].name == "email"
    assert representation.columns[0].position == 0
    assert representation.columns[0].dtype == "string"
    assert representation.columns[0].null_ratio == 0.0
    assert representation.columns[0].unique_ratio == 1.0
    assert representation.columns[0].sample_values == [
        "alice@example.com",
        "bob@example.com",
    ]
    assert representation.columns[0].detected_patterns == [
        "email"
    ]

    assert representation.columns[1].name == "age"
    assert representation.columns[1].dtype == "integer"
    assert representation.columns[1].detected_patterns == []
    assert representation.columns[1].numeric_stats == {
        "min": 20.0,
        "max": 30.0,
        "mean": 25.0,
    }


def test_build_representation_without_detected_patterns() -> None:
    profiles = [
        ColumnProfile(
            name="name",
            position=0,
            dtype="string",
            null_count=0,
            null_ratio=0.0,
            non_null_count=1,
            unique_count=1,
            unique_ratio=1.0,
            sample_values=["Alice"],
            string_stats={
                "min_length": 5.0,
                "max_length": 5.0,
                "mean_length": 5.0,
            },
        )
    ]

    patterns = [
        ColumnPatterns(
            column_name="name",
            patterns=[],
        )
    ]

    representation = TableRepresentationBuilder().build(
        profiles=profiles,
        patterns=patterns,
        row_count=1,
    )

    assert representation.columns[0].name == "name"
    assert representation.columns[0].detected_patterns == []


def test_rejects_mismatched_profiles_and_patterns() -> None:
    profiles = [
        ColumnProfile(
            name="name",
            position=0,
            dtype="string",
            null_count=0,
            null_ratio=0.0,
            non_null_count=0,
            unique_count=0,
            unique_ratio=0.0,
        )
    ]

    patterns = []

    try:
        TableRepresentationBuilder().build(
            profiles=profiles,
            patterns=patterns,
            row_count=0,
        )
        assert False
    except ValueError as exc:
        assert str(exc) == (
            "Profiles and patterns must contain the same "
            "number of columns."
        )