from app.genai.response.models import NormalizationProposal
from app.postprocessing.normalizer import normalize_table
from app.postprocessing.report import build_report, format_report
from app.preprocessing.csv.models import CSVTable


TABLE = CSVTable(
    columns=["emp_no", "monthly_pay"],
    rows=[
        {"emp_no": "1001", "monthly_pay": "3200 EUR"},
        {"emp_no": "1002", "monthly_pay": "4100 EUR"},
        {"emp_no": "1003", "monthly_pay": "5000 EUR"},
    ],
)


def build_proposal(
    fields: list[str],
    mappings: list[tuple[str, str, float]],
    dtype: str = "integer",
) -> NormalizationProposal:
    return NormalizationProposal.model_validate(
        {
            "normalized_schema": [
                {
                    "name": name,
                    "dtype": dtype,
                    "text_case": "none",
                    "description": f"The {name}.",
                }
                for name in fields
            ],
            "mappings": [
                {
                    "source_column": source,
                    "target_field": target,
                    "confidence": confidence,
                    "reason": f"{source} looks like {target}.",
                }
                for source, target, confidence in mappings
            ],
        }
    )


def report_for(
    proposal: NormalizationProposal,
    max_rows: int = 10,
) -> str:
    return format_report(
        TABLE,
        proposal,
        normalize_table(TABLE, proposal),
        "fake-model",
        max_rows=max_rows,
    )


def build_report_for(proposal: NormalizationProposal) -> dict:
    return build_report(
        TABLE,
        proposal,
        normalize_table(TABLE, proposal),
        "fake-model",
    )


def find_line(report: str, *parts: str) -> str:
    return next(
        line
        for line in report.splitlines()
        if all(part in line for part in parts)
    )


def test_report_shows_schema_mappings_and_normalized_rows() -> None:
    proposal = build_proposal(
        ["employee_id", "salary"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "salary", 0.80),
        ],
    )

    report = report_for(proposal)

    assert "=== Normalization result (fake-model) ===" in report
    assert find_line(report, "employee_id", "integer").split() == [
        "employee_id",
        "integer",
        "none",
        "The",
        "employee_id.",
    ]

    assert (
        find_line(report, "emp_no", "0.97").split()[3]
        == "high_confidence"
    )
    assert (
        find_line(report, "monthly_pay", "0.80").split()[3]
        == "review_required"
    )

    assert "Normalized rows (3 of 3):" in report
    assert find_line(report, "employee_id", "salary_currency").split() == [
        "employee_id",
        "salary",
        "salary_currency",
    ]
    assert find_line(report, "1001").split() == ["1001", "3200", "EUR"]
    assert "Warnings:" not in report


def test_report_warns_about_mapping_problems() -> None:
    proposal = build_proposal(
        ["employee_id"],
        [
            ("emp_no", "employee_id", 0.97),
            ("bonus", "employee_id", 0.50),
            ("emp_no", "staff_number", 0.40),
        ],
    )

    report = report_for(proposal)

    assert (
        "'monthly_pay' has no mapping and keeps its original name."
        in report
    )
    assert "Mapping source 'bonus' is not a column in the CSV." in report
    assert (
        "Mapping target 'staff_number' is not in the proposed schema."
        in report
    )
    assert "emp_no, bonus all map to 'employee_id'." in report


def test_report_limits_normalized_rows() -> None:
    proposal = build_proposal(
        ["employee_id", "salary"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "salary", 0.97),
        ],
    )

    report = report_for(proposal, max_rows=2)

    assert "Normalized rows (2 of 3):" in report
    assert "1002" in report
    assert "1003" not in report


def test_build_report_returns_structured_result() -> None:
    proposal = build_proposal(
        ["employee_id", "salary"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "salary", 0.80),
        ],
    )

    report = build_report_for(proposal)

    assert report == {
        "mappings": [
            {
                "source": "emp_no",
                "target": "employee_id",
                "dtype": "integer",
                "confidence": 0.97,
                "status": "high_confidence",
                "description": "The employee_id.",
                "reason": "emp_no looks like employee_id.",
            },
            {
                "source": "monthly_pay",
                "target": "salary",
                "dtype": "integer",
                "confidence": 0.80,
                "status": "review_required",
                "description": "The salary.",
                "reason": "monthly_pay looks like salary.",
            },
        ],
        "summary": {
            "rows": 3,
            "rows_changed": 3,
            "rows_with_unconverted_values": 0,
            "columns_in_file": 2,
            "columns_mapped_by_gemini": 2,
            "columns_not_mapped": 0,
            "fields_proposed_by_gemini": 2,
            "mappings_high_confidence": 1,
            "mappings_to_review": 1,
            "review_threshold": 0.95,
            "warnings": 0,
        },
        "warnings": [],
        "normalized": {
            "columns": ["employee_id", "salary", "salary_currency"],
            "rows": [
                {
                    "employee_id": "1001",
                    "salary": "3200",
                    "salary_currency": "EUR",
                },
                {
                    "employee_id": "1002",
                    "salary": "4100",
                    "salary_currency": "EUR",
                },
                {
                    "employee_id": "1003",
                    "salary": "5000",
                    "salary_currency": "EUR",
                },
            ],
        },
        "model": "fake-model",
    }


def test_build_report_includes_normalization_warnings() -> None:
    proposal = build_proposal(
        ["salary"],
        [
            ("emp_no", "salary", 0.97),
            ("monthly_pay", "salary", 0.97),
        ],
        dtype="boolean",
    )

    report = build_report_for(proposal)

    assert report["warnings"][-2:] == [
        "3 of 3 values in 'emp_no' could not be converted to boolean and "
        "were kept as they are, for example '1001', '1002', '1003'.",
        "3 of 3 values in 'monthly_pay' could not be converted to boolean "
        "and were kept as they are, for example '3200 EUR', '4100 EUR', "
        "'5000 EUR'.",
    ]
    assert report["summary"]["warnings"] == len(report["warnings"])


def test_build_report_keeps_columns_that_map_to_the_same_target() -> None:
    proposal = build_proposal(
        ["employee_id"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "employee_id", 0.50),
        ],
    )

    report = build_report_for(proposal)

    assert [
        (mapping["source"], mapping["target"], mapping["dtype"])
        for mapping in report["mappings"]
    ] == [
        ("emp_no", "employee_id", "integer"),
        ("monthly_pay", "employee_id", "integer"),
    ]
    assert report["warnings"] == [
        "emp_no, monthly_pay all map to 'employee_id'.",
    ]
    assert report["normalized"]["rows"][0] == {
        "employee_id (emp_no)": "1001",
        "employee_id (monthly_pay)": "3200",
        "employee_id_currency": "EUR",
    }


def test_build_report_warns_about_unused_schema_fields() -> None:
    proposal = build_proposal(
        ["employee_id", "salary", "bonus"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "salary", 0.97),
        ],
    )

    report = build_report_for(proposal)

    assert "bonus" not in [
        mapping["target"]
        for mapping in report["mappings"]
    ]
    assert report["summary"]["fields_proposed_by_gemini"] == 3
    assert report["warnings"] == [
        "Proposed field 'bonus' has no source column.",
    ]


def test_build_report_leaves_dtype_empty_for_target_outside_schema() -> None:
    proposal = build_proposal(
        ["employee_id"],
        [
            ("emp_no", "employee_id", 0.97),
            ("monthly_pay", "salary", 0.97),
        ],
    )

    report = build_report_for(proposal)

    assert report["mappings"][1] == {
        "source": "monthly_pay",
        "target": "salary",
        "dtype": None,
        "confidence": 0.97,
        "status": "high_confidence",
        "description": None,
        "reason": "monthly_pay looks like salary.",
    }
    assert (
        "Mapping target 'salary' is not in the proposed schema."
        in report["warnings"]
    )
    # Values of a target outside the schema are copied unchanged.
    assert report["normalized"]["rows"][0]["salary"] == "3200 EUR"
