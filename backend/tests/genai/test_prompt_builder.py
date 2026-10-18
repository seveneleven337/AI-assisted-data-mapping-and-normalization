from app.genai.prompts.builder import PromptBuilder
from app.genai.representation.models import (
    AIColumnRepresentation,
    AIRepresentation,
)


def test_build_prompt_contains_system_instructions() -> None:
    representation = AIRepresentation(
        table={
            "row_count": 2,
            "column_count": 1,
        },
        columns=[
            AIColumnRepresentation(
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

    prompt = PromptBuilder().build(representation)

    assert "You are an AI data normalization assistant." in prompt
    assert "Propose a normalized schema" in prompt
    assert "Create a mapping for each source column." in prompt
    assert "Do not modify the source dataset." in prompt


def test_build_prompt_contains_table_representation() -> None:
    representation = AIRepresentation(
        table={
            "row_count": 2,
            "column_count": 1,
        },
        columns=[
            AIColumnRepresentation(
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

    prompt = PromptBuilder().build(representation)

    assert '"row_count": 2' in prompt
    assert '"column_count": 1' in prompt
    assert '"name": "email"' in prompt
    assert '"dtype": "string"' in prompt
    assert '"detected_patterns": [' in prompt
    assert '"email"' in prompt


def test_build_prompt_contains_domain_information() -> None:
    representation = AIRepresentation(
        table={
            "row_count": 2,
            "column_count": 1,
        },
        columns=[],
        domain="hr",
        domain_knowledge=[
            {
                "name": "employee_email",
                "description": (
                    "Email address associated with an employee."
                ),
                "aliases": [
                    "email",
                    "work_email",
                ],
            }
        ],
    )

    prompt = PromptBuilder().build(representation)

    assert '"domain": "hr"' in prompt
    assert '"name": "employee_email"' in prompt
    assert '"work_email"' in prompt

def test_build_prompt_contains_user_context() -> None:
    representation = AIRepresentation(
        table={
            "row_count": 0,
            "column_count": 0,
        },
        columns=[],
        user_context="pay is the monthly salary in euros",
    )

    prompt = PromptBuilder().build(representation)

    assert "User context, when given" in prompt
    assert '"user_context": "pay is the monthly salary in euros"' in prompt
