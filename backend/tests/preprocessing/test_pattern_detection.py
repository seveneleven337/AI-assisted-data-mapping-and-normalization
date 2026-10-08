from app.preprocessing.csv.models import CSVTable
from app.preprocessing.patterns.detector import PatternDetector


def test_detect_email_pattern() -> None:
    table = CSVTable(
        columns=["email"],
        rows=[
            {"email": "alice@example.com"},
            {"email": "bob@example.com"},
            {"email": "charlie@example.com"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].column_name == "email"
    assert results[0].patterns[0].pattern == "email"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_url_pattern() -> None:
    table = CSVTable(
        columns=["website"],
        rows=[
            {"website": "https://example.com"},
            {"website": "https://example.org"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "url"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_uuid_pattern() -> None:
    table = CSVTable(
        columns=["id"],
        rows=[
            {"id": "550e8400-e29b-41d4-a716-446655440000"},
            {"id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "uuid"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_phone_pattern() -> None:
    table = CSVTable(
        columns=["phone"],
        rows=[
            {"phone": "+358 40 123 4567"},
            {"phone": "+358 50 987 6543"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "phone"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_date_pattern() -> None:
    table = CSVTable(
        columns=["birth_date"],
        rows=[
            {"birth_date": "1990-01-15"},
            {"birth_date": "1985-06-20"},
            {"birth_date": "2000-12-01"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "date"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_datetime_pattern() -> None:
    table = CSVTable(
        columns=["created_at"],
        rows=[
            {"created_at": "2026-01-15 10:30:00"},
            {"created_at": "2026-02-20 14:45:00"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "datetime"
    assert results[0].patterns[0].match_ratio == 1.0


def test_ignore_column_with_insufficient_pattern_matches() -> None:
    table = CSVTable(
        columns=["email"],
        rows=[
            {"email": "alice@example.com"},
            {"email": "not-an-email"},
            {"email": "also-not-an-email"},
            {"email": "bob@example.com"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns == []


def test_ignore_empty_values_when_detecting_patterns() -> None:
    table = CSVTable(
        columns=["email"],
        rows=[
            {"email": "alice@example.com"},
            {"email": ""},
            {"email": "bob@example.com"},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].patterns[0].pattern == "email"
    assert results[0].patterns[0].match_ratio == 1.0


def test_detect_multiple_columns() -> None:
    table = CSVTable(
        columns=["email", "website"],
        rows=[
            {
                "email": "alice@example.com",
                "website": "https://example.com",
            },
            {
                "email": "bob@example.com",
                "website": "https://example.org",
            },
        ],
    )

    results = PatternDetector().detect(table)

    assert len(results) == 2
    assert results[0].column_name == "email"
    assert results[0].patterns[0].pattern == "email"
    assert results[1].column_name == "website"
    assert results[1].patterns[0].pattern == "url"


def test_empty_column_has_no_patterns() -> None:
    table = CSVTable(
        columns=["email"],
        rows=[
            {"email": ""},
            {"email": ""},
        ],
    )

    results = PatternDetector().detect(table)

    assert results[0].column_name == "email"
    assert results[0].patterns == []