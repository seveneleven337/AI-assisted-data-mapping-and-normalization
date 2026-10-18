import csv
import io

from app.preprocessing.csv.models import CSVTable


class CSVIngestionError(ValueError):
    """Raised when CSV input cannot be ingested."""


class CSVIngestionService:
    def ingest(self, content: bytes) -> CSVTable:
        if not content:
            raise CSVIngestionError(
                "CSV content is empty. Choose a file with a header row "
                "and data."
            )

        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise CSVIngestionError(
                "CSV must use UTF-8 encoding. Save the file as CSV UTF-8 "
                "and upload it again."
            ) from exc

        if not text.strip():
            raise CSVIngestionError(
                "CSV content is empty. Choose a file with a header row "
                "and data."
            )

        reader = csv.DictReader(io.StringIO(text))

        if not reader.fieldnames:
            raise CSVIngestionError(
                "CSV must contain a header row. Put the column names in "
                "the first row."
            )

        columns = [
            column.strip()
            for column in reader.fieldnames
            if column is not None
        ]

        if not columns or any(not column for column in columns):
            raise CSVIngestionError(
                "CSV contains an invalid header. Give every column in the "
                "first row a name."
            )

        if len(columns) != len(set(columns)):
            raise CSVIngestionError(
                "CSV contains duplicate column names. Rename the columns "
                "so each name is used once."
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