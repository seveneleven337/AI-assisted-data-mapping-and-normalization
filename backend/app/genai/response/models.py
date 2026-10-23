"""
Data models for the response. This structures how the LLM should respond.
NormalizedField represents a normalized field, ColumnMapping represents a mapping from a source column to a normalized field, and NormalizationProposal is the entire proposal including the normalized schema and the mappings.
Gemini only proposes; the backend normalizes the values (app/postprocessing/normalizer.py) using the dtype and text_case of each field, so both are limited to values the backend can apply.
"""

from typing import Literal

from pydantic import BaseModel, Field


DType = Literal["string", "integer", "float", "boolean", "date", "datetime"]
TextCase = Literal["lower", "upper", "title", "none"]


class NormalizedField(BaseModel):
    name: str = Field(
        description="Name of the normalized field in snake_case.",
    )
    dtype: DType = Field(
        description=(
            "Data type of the field. The system converts every value of "
            "the field to it. Use integer or float for money amounts; the "
            "system moves the currency to a separate column."
        ),
    )
    text_case: TextCase = Field(
        description=(
            "Case the system applies to the values of a string field so "
            "they are consistent, for example title for names and job "
            "titles, lower for emails and upper for codes. Use none for "
            "free text, identifiers and fields that are not strings."
        ),
    )
    description: str = Field(
        description="Short description of what the field contains.",
    )


class ColumnMapping(BaseModel):
    source_column: str = Field(
        description="Exact name of the source column.",
    )
    target_field: str = Field(
        description="Name of the normalized field the column maps to.",
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence in the mapping, from 0 to 1.",
    )
    reason: str = Field(
        description="Concise explanation of the mapping.",
    )


class NormalizationProposal(BaseModel):
    # The schema is listed first, so Gemini writes the schema before the
    # mappings and can map the columns to the fields it just proposed.
    normalized_schema: list[NormalizedField]
    mappings: list[ColumnMapping]