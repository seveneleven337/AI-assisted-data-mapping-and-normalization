import json

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


CSV_CONTENT = (
    "emp_no,monthly_pay,notes\n"
    "1001,3200,first\n"
    "1002,4100,second\n"
)


def post_normalize(
    mappings: object,
    csv_content: str = CSV_CONTENT,
    filename: str = "employees.csv",
):
    return client.post(
        "/normalize",
        files={
            "file": (
                filename,
                csv_content,
                "text/csv",
            )
        },
        data={
            "mappings": (
                mappings
                if isinstance(mappings, str)
                else json.dumps(mappings)
            ),
        },
    )


def test_normalize_returns_csv_with_renamed_columns() -> None:
    response = post_normalize(
        [
            {"source": "emp_no", "target": "employee_id"},
            {"source": "monthly_pay", "target": "salary"},
        ]
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"] == (
        'attachment; filename="employees_normalized.csv"'
    )
    assert response.text == (
        "employee_id,salary,notes\r\n"
        "1001,3200,first\r\n"
        "1002,4100,second\r\n"
    )


def test_normalize_accepts_mappings_from_analyze() -> None:
    # The mappings from /analyze have extra fields, which are ignored.
    response = post_normalize(
        [
            {
                "source": "emp_no",
                "target": "employee_id",
                "confidence": 0.97,
                "status": "high_confidence",
                "reason": "Looks like an employee number.",
            },
            {
                "source": "bonus",
                "target": "bonus",
                "confidence": 0.40,
                "status": "review_required",
                "reason": "Not a column in the CSV.",
            },
        ]
    )

    assert response.status_code == 200
    assert response.text.splitlines()[0] == "employee_id,monthly_pay,notes"


def test_normalize_uses_safe_download_name() -> None:
    response = post_normalize(
        [],
        filename="hr data (2).csv",
    )

    assert response.headers["content-disposition"] == (
        'attachment; filename="hr_data__2__normalized.csv"'
    )


def test_normalize_rejects_invalid_mappings() -> None:
    response = post_normalize([{"source": "emp_no"}])

    assert response.status_code == 422
    assert response.json() == {
        "status": False,
        "code": 422,
        "message": (
            "Mappings must be a JSON list of objects with source and "
            "target, like the mappings returned by /analyze."
        ),
        "data": None,
    }


def test_normalize_rejects_mappings_that_are_not_json() -> None:
    response = post_normalize("emp_no -> employee_id")

    assert response.status_code == 422


def test_normalize_requires_mappings() -> None:
    response = client.post(
        "/normalize",
        files={"file": ("employees.csv", CSV_CONTENT, "text/csv")},
    )

    body = response.json()

    assert response.status_code == 422
    assert body["data"][0]["loc"] == ["body", "mappings"]


def test_normalize_rejects_non_csv_file() -> None:
    response = post_normalize([], filename="employees.xlsx")

    assert response.status_code == 400
    assert response.json()["message"] == (
        "Only CSV files are supported. Choose a file that ends in .csv."
    )
