from app.genai.representation.serializer import (
    AIRepresentationSerializer,
)
from app.preprocessing.domain.dictionaries.hr import (
    HR_DOMAIN_KNOWLEDGE,
)
from app.preprocessing.representation.models import (
    ColumnRepresentation,
    TableRepresentation,
)


def test_serialize_table_representation() -> None:
    table = TableRepresentation(
        row_count=2,
        column_count=1,
        columns=[
            ColumnRepresentation(
                name="email",
                position=0,
                dtype="string",
                null_ratio=0.0,
                unique_ratio=1.0,
                sample_values=[
                    "alice@example.com",
                    "bob@example.com",
                ],
                detected_patterns=["email"],
            )
        ],
    )

    result = AIRepresentationSerializer().serialize(table)

    assert result.table == {
        "row_count": 2,
        "column_count": 1,
    }

    assert len(result.columns) == 1

    column = result.columns[0]

    assert column.name == "email"
    assert column.position == 0
    assert column.dtype == "string"
    assert column.null_ratio == 0.0
    assert column.unique_ratio == 1.0
    assert column.sample_values == [
        "alice@example.com",
        "bob@example.com",
    ]
    assert column.detected_patterns == ["email"]

    assert result.domain is None
    assert result.domain_knowledge == []


def test_serialize_with_domain_knowledge() -> None:
    table = TableRepresentation(
        row_count=2,
        column_count=1,
        columns=[
            ColumnRepresentation(
                name="employee_email",
                position=0,
                dtype="string",
                null_ratio=0.0,
                unique_ratio=1.0,
                sample_values=[
                    "alice@example.com",
                    "bob@example.com",
                ],
                detected_patterns=["email"],
            )
        ],
    )

    result = AIRepresentationSerializer().serialize(
        table,
        domain_knowledge=HR_DOMAIN_KNOWLEDGE,
    )

    assert result.domain == "hr"
    assert len(result.domain_knowledge) > 0

    employee_email = next(
        concept
        for concept in result.domain_knowledge
        if concept["name"] == "employee_email"
    )

    assert employee_email["description"] == (
        "Email address associated with an employee."
    )

    assert "work_email" in employee_email["aliases"]


def test_serialize_domain_without_domain_knowledge() -> None:
    table = TableRepresentation(
        row_count=1,
        column_count=1,
        columns=[
            ColumnRepresentation(
                name="invoice_total",
                position=0,
                dtype="float",
                null_ratio=0.0,
                unique_ratio=1.0,
                sample_values=["120.50"],
            )
        ],
    )

    result = AIRepresentationSerializer().serialize(
        table,
        domain="finance",
    )

    assert result.domain == "finance"
    assert result.domain_knowledge == []


def test_serializer_does_not_mutate_source_representation() -> None:
    sample_values = ["Alice", "Bob"]
    detected_patterns = ["email"]

    table = TableRepresentation(
        row_count=2,
        column_count=1,
        columns=[
            ColumnRepresentation(
                name="email",
                position=0,
                dtype="string",
                null_ratio=0.0,
                unique_ratio=1.0,
                sample_values=sample_values,
                detected_patterns=detected_patterns,
            )
        ],
    )

    result = AIRepresentationSerializer().serialize(table)

    result.columns[0].sample_values.append("Charlie")
    result.columns[0].detected_patterns.append("url")

    assert sample_values == ["Alice", "Bob"]
    assert detected_patterns == ["email"]

def test_serializer_includes_trimmed_user_context() -> None:
    table = TableRepresentation(
        row_count=0,
        column_count=0,
        columns=[],
    )

    serializer = AIRepresentationSerializer()

    assert serializer.serialize(
        table,
        user_context="  pay is monthly  ",
    ).user_context == "pay is monthly"
    assert serializer.serialize(
        table,
        user_context="   ",
    ).user_context is None
    assert serializer.serialize(table).user_context is None
