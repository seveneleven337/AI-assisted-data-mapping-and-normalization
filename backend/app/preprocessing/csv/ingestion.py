import csv
import io

from app.preprocessing.csv.models import CSVTable


class CSVIngestionError(ValueError):
    """Raised when CSV input cannot be ingested."""


class CSVIngestionService:
    def ingest(self, content: bytes) -> CSVTable:
        if not content:
            raise CSVIngestionError("CSV content is empty.")

        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise CSVIngestionError(
                "CSV must use UTF-8 encoding."
            ) from exc

        if not text.strip():
            raise CSVIngestionError("CSV content is empty.")

        reader = csv.DictReader(io.StringIO(text))

        if not reader.fieldnames:
            raise CSVIngestionError(
                "CSV must contain a header row."
            )

        columns = [
            column.strip()
            for column in reader.fieldnames
            if column is not None
        ]

        if not columns or any(not column for column in columns):
            raise CSVIngestionError(
                "CSV contains an invalid header."
            )

        if len(columns) != len(set(columns)):
            raise CSVIngestionError(
                "CSV contains duplicate column names."
            )

        rows = [
            {
                key.strip(): value or ""
                for key, value in row.items()
                if key is not None
            }
            for row in reader
        ]

        return CSVTable(
            columns=columns,
            rows=rows,
        )