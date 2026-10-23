import pytest
from fastapi.testclient import TestClient

from app.core import download_store
from app.core.download_store import DOWNLOAD_TTL_SECONDS, save_normalized_data
from app.main import app


client = TestClient(app)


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
) -> str:
    return save_normalized_data(
        columns=columns,
        rows=rows,
        filename=filename,
    )


def test_normalize_returns_csv_download() -> None:
    response = client.get(f"/normalize/{save()}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"] == (
        'attachment; filename="employees_normalized.csv"'
    )
    assert response.text == (
        "employee_id,salary,salary_currency\r\n"
        "1001,3200,EUR\r\n"
        "1002,4100,\r\n"
    )


def test_normalize_does_not_change_values() -> None:
    download_id = save(
        columns=["job_title"],
        rows=[{"job_title": "FINANCIAL ANALYST"}],
    )

    response = client.get(f"/normalize/{download_id}")

    assert response.text.splitlines()[1] == "FINANCIAL ANALYST"


def test_normalize_names_download_without_filename() -> None:
    response = client.get(f"/normalize/{save(filename=None)}")

    assert response.headers["content-disposition"] == (
        'attachment; filename="data_normalized.csv"'
    )


def test_normalize_uses_safe_download_name() -> None:
    response = client.get(f"/normalize/{save(filename='hr data (2).csv')}")

    assert response.headers["content-disposition"] == (
        'attachment; filename="hr_data__2__normalized.csv"'
    )


def test_normalize_downloads_more_than_once() -> None:
    download_id = save()

    first = client.get(f"/normalize/{download_id}")
    second = client.get(f"/normalize/{download_id}")

    assert first.status_code == second.status_code == 200
    assert first.text == second.text


def test_normalize_keeps_table_as_saved() -> None:
    rows = [{"job_title": "Analyst"}]
    download_id = save(columns=["job_title"], rows=rows)

    # Changing the rows after saving must not change the download.
    rows[0]["job_title"] = "Changed"

    response = client.get(f"/normalize/{download_id}")

    assert response.text.splitlines()[1] == "Analyst"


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
