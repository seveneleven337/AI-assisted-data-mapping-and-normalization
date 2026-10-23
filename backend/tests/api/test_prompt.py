import pytest
from fastapi.testclient import TestClient

from app.main import app


# Remove this when the route is uncommented again.
pytestmark = pytest.mark.skip(
    reason="/prompt is disabled; uncomment it in app/api/routes/prompt.py.",
)

client = TestClient(app)


def test_prompt_csv_without_domain() -> None:
    csv_content = (
        "name,email\n"
        "Alice,alice@example.com\n"
        "Bob,bob@example.com\n"
    )

    response = client.post(
        "/prompt",
        files={
            "file": (
                "employees.csv",
                csv_content,
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] is True
    assert body["code"] == 200
    assert body["message"] == "Prompt built."

    prompt = body["data"]["prompt"]

    assert "alice@example.com" in prompt
    assert '"domain": null' in prompt
    assert '"user_context": null' in prompt


def test_prompt_csv_with_hr_domain() -> None:
    csv_content = (
        "employee_email,salary\n"
        "alice@example.com,50000\n"
        "bob@example.com,60000\n"
    )

    response = client.post(
        "/prompt",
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

    prompt = response.json()["data"]["prompt"]

    assert '"domain": "hr"' in prompt
    assert '"name": "employee_email"' in prompt
    assert '"name": "salary"' in prompt


def test_prompt_csv_with_domain_without_dictionary() -> None:
    csv_content = (
        "invoice_no,total\n"
        "INV-001,120.50\n"
        "INV-002,99.90\n"
    )

    response = client.post(
        "/prompt",
        files={
            "file": (
                "invoices.csv",
                csv_content,
                "text/csv",
            )
        },
        data={
            "domain": " Finance ",
        },
    )

    assert response.status_code == 200

    prompt = response.json()["data"]["prompt"]

    assert '"domain": "finance"' in prompt
    assert '"domain_knowledge": []' in prompt


def test_prompt_includes_user_context() -> None:
    response = client.post(
        "/prompt",
        files={
            "file": (
                "employees.csv",
                "emp_no,pay\n1001,3200\n",
                "text/csv",
            )
        },
        data={
            "context": " pay is the monthly salary in euros ",
        },
    )

    assert response.status_code == 200

    prompt = response.json()["data"]["prompt"]

    assert '"user_context": "pay is the monthly salary in euros"' in prompt


def test_prompt_rejects_non_csv_file() -> None:
    response = client.post(
        "/prompt",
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
        "status": False,
        "code": 400,
        "message": (
            "Only CSV files are supported. Choose a file that ends in .csv."
        ),
        "data": None,
    }


def test_prompt_rejects_invalid_csv() -> None:
    response = client.post(
        "/prompt",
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
        "status": False,
        "code": 400,
        "message": (
            "CSV content is empty. Choose a file with a header row and data."
        ),
        "data": None,
    }
