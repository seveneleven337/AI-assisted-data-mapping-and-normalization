import pytest

from app.preprocessing.csv.ingestion import (
    CSVIngestionError,
    CSVIngestionService,
)


@pytest.fixture
def service() -> CSVIngestionService:
    return CSVIngestionService()


def test_ingest_valid_csv(service: CSVIngestionService) -> None:
    content = (
        b"name,email,age\n"
        b"Alice,alice@example.com,30\n"
        b"Bob,bob@example.com,25\n"
    )

    result = service.ingest(content)

    assert result.columns == ["name", "email", "age"]
    assert result.rows == [
        {
            "name": "Alice",
            "email": "alice@example.com",
            "age": "30",
        },
        {
            "name": "Bob",
            "email": "bob@example.com",
            "age": "25",
        },
    ]


def test_ingest_empty_csv(service: CSVIngestionService) -> None:
    with pytest.raises(
        CSVIngestionError,
        match="CSV content is empty",
    ):
        service.ingest(b"")


def test_ingest_invalid_encoding(
    service: CSVIngestionService,
) -> None:
    with pytest.raises(
        CSVIngestionError,
        match="CSV must use UTF-8 encoding",
    ):
        service.ingest(b"\xff\xfe\x00")


def test_ingest_without_header(
    service: CSVIngestionService,
) -> None:
    with pytest.raises(
        CSVIngestionError,
        match="CSV content is empty",
    ):
        service.ingest(b"\n\n")


def test_ingest_utf8_bom(service: CSVIngestionService) -> None:
    content = (
        b"\xef\xbb\xbfname,email\n"
        b"Alice,alice@example.com\n"
    )

    result = service.ingest(content)

    assert result.columns == ["name", "email"]
    assert result.rows == [
        {
            "name": "Alice",
            "email": "alice@example.com",
        }
    ]

def test_ingest_duplicate_columns(
    service: CSVIngestionService,
) -> None:
    content = (
        b"name,name,email\n"
        b"Alice,Smith,alice@example.com\n"
    )

    with pytest.raises(
        CSVIngestionError,
        match="duplicate column names",
    ):
        service.ingest(content)