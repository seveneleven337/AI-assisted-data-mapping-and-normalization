from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


# The shape of data.normalized in the /analyze response.
NORMALIZED = {
    "columns": ["employee_id", "salary", "salary_currency"],
    "rows": [
        {"employee_id": "1001", "salary": "3200", "salary_currency": "EUR"},
        {"employee_id": "1002", "salary": "4100", "salary_currency": ""},
    ],
}


def test_normalize_returns_csv_download() -> None:
    response = client.post(
        "/normalize",
        json={**NORMALIZED, "filename": "employees.csv"},
    )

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
    response = client.post(
        "/normalize",
        json={
            "columns": ["job_title"],
            "rows": [{"job_title": "FINANCIAL ANALYST"}],
        },
    )

    assert response.text.splitlines()[1] == "FINANCIAL ANALYST"


def test_normalize_names_download_without_filename() -> None:
    response = client.post("/normalize", json=NORMALIZED)

    assert response.headers["content-disposition"] == (
        'attachment; filename="data_normalized.csv"'
    )


def test_normalize_uses_safe_download_name() -> None:
    response = client.post(
        "/normalize",
        json={**NORMALIZED, "filename": "hr data (2).csv"},
    )

    assert response.headers["content-disposition"] == (
        'attachment; filename="hr_data__2__normalized.csv"'
    )


def test_normalize_rejects_duplicate_columns() -> None:
    response = client.post(
        "/normalize",
        json={
            "columns": ["salary", "salary"],
            "rows": [],
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "status": False,
        "code": 422,
        "message": (
            "Column names must be unique. Send the normalized table from "
            "/analyze as it is."
        ),
        "data": None,
    }


def test_normalize_rejects_missing_columns() -> None:
    response = client.post("/normalize", json={"rows": []})

    body = response.json()

    assert response.status_code == 422
    assert body["data"][0]["loc"] == ["body", "columns"]


def test_normalize_rejects_values_that_are_not_text() -> None:
    response = client.post(
        "/normalize",
        json={
            "columns": ["salary"],
            "rows": [{"salary": {"amount": 3200}}],
        },
    )

    assert response.status_code == 422
