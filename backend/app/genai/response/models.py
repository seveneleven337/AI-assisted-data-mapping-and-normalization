"""
Data models for the response. This structures how the LLM should respond. 
NormalizedField represents a normalized field, ColumnMapping represents a mapping from a source column to a normalized field, and NormalizationProposal is the entire proposal including the normalized schema and the mappings.
"""

from pydantic import BaseModel, Field


class NormalizedField(BaseModel):
    name: str = Field(
        description="Name of the normalized field in snake_case.",
    )
    dtype: str = Field(
        description=(
            "Expected data type of the field, for example string, "
            "integer, float, boolean, date or datetime."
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