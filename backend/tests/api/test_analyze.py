from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_analyze_csv_without_domain() -> None:
    csv_content = (
        "name,email\n"
        "Alice,alice@example.com\n"
        "Bob,bob@example.com\n"
    )

    response = client.post(
        "/analyze",
        files={
            "file": (
                "employees.csv",
                csv_content,
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "prompt" in data
    assert "alice@example.com" in data["prompt"]
    assert '"domain": null' in data["prompt"]


def test_analyze_csv_with_hr_domain() -> None:
    csv_content = (
        "employee_email,salary\n"
        "alice@example.com,50000\n"
        "bob@example.com,60000\n"
    )

    response = client.post(
        "/analyze",
        files={
            "file": (
                "employees.csv",
                csv_content,
                "text/csv",
            )
        },
        data={
            "domain": "hr",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "prompt" in data
    assert '"domain": "hr"' in data["prompt"]
    assert '"name": "employee_email"' in data["prompt"]
    assert '"name": "salary"' in data["prompt"]


def test_analyze_rejects_non_csv_file() -> None:
    response = client.post(
        "/analyze",
        files={
            "file": (
                "employees.xlsx",
                b"not a csv",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Only CSV files are supported."
    }


def test_analyze_rejects_invalid_csv() -> None:
    response = client.post(
        "/analyze",
        files={
            "file": (
                "employees.csv",
                b"",
                "text/csv",
            )
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "CSV content is empty."
    }