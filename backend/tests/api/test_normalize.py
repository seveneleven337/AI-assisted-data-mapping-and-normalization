from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.api.routes.normalize import XLSX_MEDIA_TYPE
from app.core import download_store
from app.core.download_store import DOWNLOAD_TTL_SECONDS, save_normalized_data
from app.main import app
from app.postprocessing.export import read_analysis


client = TestClient(app)


def read_rows(content: bytes) -> list[tuple[str | None, ...]]:
    worksheet = load_workbook(BytesIO(content)).active
    return list(worksheet.iter_rows(values_only=True))


# The shape of data.normalized in the /analyze response, which /analyze
# saves for download.
COLUMNS = ["employee_id", "salary", "salary_currency"]
ROWS = [
    {"employee_id": "1001", "salary": "3200", "salary_currency": "EUR"},
    {"employee_id": "1002", "salary": "4100", "salary_currency": ""},
]


def save(
    columns: list[str] = COLUMNS,
    rows: list[dict[str, str | None]] = ROWS,
    filename: str | None = "employees.csv",
    analysis: str | None = None,
) -> str:
    return save_normalized_data(
        columns=columns,
        rows=rows,
        filename=filename,
        analysis=analysis,
    )


def test_normalize_returns_xlsx_download() -> None:
    response = client.get(f"/normalize/{save()}")

    assert response.status_code == 200
    assert response.headers["content-type"] == XLSX_MEDIA_TYPE
    assert response.headers["content-disposition"] == (
        'attachment; filename="employees_normalized.xlsx"'
    )
    assert read_rows(response.content) == [
        ("employee_id", "salary", "salary_currency"),
        ("1001", "3200", "EUR"),
        ("1002", "4100", None),
    ]


def test_normalize_stores_the_analysis_with_its_download_id() -> None:
    # /analyze saves its response before the download_id exists.
    download_id = save(
        analysis=(
            '{"status":true,"code":200,"message":"Created.",'
            '"data":{"model":"gemini-test","tokens":null}}'
        ),
    )

    response = client.get(f"/normalize/{download_id}")

    assert read_analysis(response.content) == {
        "status": True,
        "code": 200,
        "message": "Created.",
        "data": {
            "model": "gemini-test",
            "tokens": None,
            "download_id": download_id,
        },
    }
    assert read_rows(response.content)[0] == tuple(COLUMNS)


def test_normalize_without_a_saved_analysis_has_no_metadata() -> None:
    response = client.get(f"/normalize/{save()}")

    assert read_analysis(response.content) is None


def test_normalize_does_not_change_values() -> None:
    download_id = save(
        columns=["job_title"],
        rows=[{"job_title": "FINANCIAL ANALYST"}],
    )

    response = client.get(f"/normalize/{download_id}")

    assert read_rows(response.content)[1] == ("FINANCIAL ANALYST",)


def test_normalize_names_download_without_filename() -> None:
    response = client.get(f"/normalize/{save(filename=None)}")

    assert response.headers["content-disposition"] == (
        'attachment; filename="data_normalized.xlsx"'
    )


def test_normalize_uses_safe_download_name() -> None:
    response = client.get(f"/normalize/{save(filename='hr data (2).csv')}")

    assert response.headers["content-disposition"] == (
        'attachment; filename="hr_data__2__normalized.xlsx"'
    )


def test_normalize_downloads_more_than_once() -> None:
    download_id = save()

    first = client.get(f"/normalize/{download_id}")
    second = client.get(f"/normalize/{download_id}")

    assert first.status_code == second.status_code == 200
    # The bytes differ, because each file records when it was created.
    assert read_rows(first.content) == read_rows(second.content)


def test_normalize_keeps_table_as_saved() -> None:
    rows = [{"job_title": "Analyst"}]
    download_id = save(columns=["job_title"], rows=rows)

    # Changing the rows after saving must not change the download.
    rows[0]["job_title"] = "Changed"

    response = client.get(f"/normalize/{download_id}")

    assert read_rows(response.content)[1] == ("Analyst",)


def test_normalize_rejects_unknown_download() -> None:
    response = client.get("/normalize/unknown")

    assert response.status_code == 404
    assert response.json() == {
        "status": False,
        "code": 404,
        "message": (
            "The download was not found or has expired. "
            "Run /analyze again to generate a new download."
        ),
        "data": None,
    }


def test_normalize_expires_download_after_30_minutes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [1000.0]
    monkeypatch.setattr(download_store, "monotonic", lambda: clock[0])

    download_id = save()

    clock[0] += DOWNLOAD_TTL_SECONDS - 1
    assert client.get(f"/normalize/{download_id}").status_code == 200

    clock[0] += 1
    assert client.get(f"/normalize/{download_id}").status_code == 404

    assert DOWNLOAD_TTL_SECONDS == 30 * 60


def test_normalize_rejects_stored_duplicate_columns() -> None:
    download_id = save(columns=["salary", "salary"], rows=[])

    response = client.get(f"/normalize/{download_id}")

    assert response.status_code == 500
    assert response.json()["message"] == (
        "The stored normalized table contains duplicate columns."
    )
