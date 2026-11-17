from pydantic import BaseModel, Field
from typing import Any

# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

class BackendDomain(BaseModel):
    sent: bool | None = None            # domain knowledge requested in the UI
    name: str | None = None
    has_knowledge: bool | None = None   # the backend had knowledge for that domain

class BackendNormalized(BaseModel):
    columns: list[str] = []
    rows: list[dict[str, Any]] = []

class BackendTime(BaseModel):
    preprocessing_ms: float | None = None
    gemini_ms: float | None = None
    postprocessing_ms: float | None = None

class BackendTokens(BaseModel):
    prompt: int | None = None
    response: int | None = None
    thinking: int | None = None
    total: int | None = None

class BackendSummary(BaseModel):
    rows: int | None = None

class CategoryAccuracy(BaseModel):
    accuracy: float | None   # None when the AI mapped nothing in this category
    correct: int
    total: int

# class CategorySchemaAccuracy(BaseModel):
#     name_accuracy: float | None    # None when no proposed field falls in this category
#     correct: int
#     total: int
#     concept_recall: float | None   # None when the benchmark has no concepts in this category
#     covered: int
#     concept_total: int             # benchmark sources in this category

class CriterionResult(BaseModel):
    metric: str
    operator: str                 # ">=" or "<="
    threshold: float
    actual: float | None
    based_on: int                 # items behind the rate
    status: str                   # passed | failed | not_evaluated

class EvaluationTiming(BaseModel):
    evaluation_ms: float   # time spent computing the metrics

class EvaluationWarning(BaseModel):
    code: str
    message: str

class GroundTruthItem(BaseModel):
    source_field: str
    ground_truth_schema_field: str
    difficulty_category: str

class Mapping(BaseModel):
    source: str
    target: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str | None = None

class MappingMetrics(BaseModel):
    mapping_accuracy: float | None
    coverage: float | None
    high_confidence_accuracy: float | None
    human_review_rate: float | None

class MappingResult(BaseModel):
    source: str
    target: str
    expected: list[str] | None
    correct: bool
    confidence: float
    needs_review: bool
    difficulty_category: str | None
    reason: str | None = None

# class ProposedField(BaseModel):
#     name: str
#     dtype: str | None = None
#     description: str | None = None
#     sources: list[str] = []

# class ProposedSchema(BaseModel):
#     fields: list[ProposedField]

# class FieldResult(BaseModel):
#     name: str
#     sources: list[str]
#     expected: list[str] | None
#     correct: bool
#     known_concept: bool          # all sources exist in the benchmark
#     description: str | None = None

# class SchemaProposalAccuracy(BaseModel):
#     name_accuracy: float | None
#     concept_recall: float | None
#     concept_precision: float | None
#     field_results: list[FieldResult]
#     missed_concepts: list[str]   # benchmark sources no field covers
#     extra_fields: list[str]      # proposed fields with no benchmark concept

# class SchemaIssue(BaseModel):
#     type: str
#     detail: str

# class SchemaConsistency(BaseModel):
#     score: float | None
#     is_consistent: bool
#     issues: list[SchemaIssue]

# class SchemaMetrics(BaseModel):
#     proposal_accuracy: SchemaProposalAccuracy
#     consistency: SchemaConsistency
#     category_accuracy: dict[str, CategorySchemaAccuracy]

class TierResult(BaseModel):
    name: str
    description: str
    status: str                   # met | not_met | not_evaluated
    passed: int
    total: int
    criteria: list[CriterionResult]

class TokenUsage(BaseModel):
    prompt: int | None
    response: int | None
    thinking: int | None
    total: int | None
    per_mapping: float | None

class ProcessingMetrics(BaseModel):
    mapping_count: int
    rows: int | None
    preprocessing_ms: float | None
    ai_ms: float | None
    postprocessing_ms: float | None
    total_ms: float | None            # all three stages, null if any is missing
    ai_share: float | None            # ai_ms / total_ms, 0 to 1
    per_mapping_ms: float | None      # total_ms / mappings (average)
    ai_per_mapping_ms: float | None   # ai_ms / mappings (average)
    per_row_ms: float | None          # total_ms / rows
    tokens: TokenUsage | None

class SuccessCriteria(BaseModel):
    highest_tier: str | None      # strictest tier that is met, null if none
    tiers: list[TierResult]       # least to most strict

class FormatExample(BaseModel):
    row: int                       # 1-based data row
    value: str
    error: str

class ColumnConformance(BaseModel):
    source: str
    format: str
    difficulty_category: str | None = None
    target: str | None = None      # the normalized column the AI mapped this source to
    mapping_correct: bool | None = None
    status: str                    # evaluated | not_mapped | column_missing | no_rows
    conformance: float | None = None
    conforming: int = 0
    total: int = 0
    error_types: dict[str, int] = {}
    examples: list[FormatExample] = []   # first 5 failures

class ValueMetrics(BaseModel):
    rows_evaluated: int
    rows_expected: int | None
    columns_evaluated: int
    columns_unprofiled: list[str]        # ground truth columns with no format rule
    extra_columns: list[str]             # normalized columns not linked to the ground truth
    mean_column_conformance: float | None
    weakest_column_conformance: float | None
    fully_conformant_rows: float | None
    fully_conformant_row_count: int
    per_column: list[ColumnConformance]
    notes: list[EvaluationWarning]

class EvaluationResponse(BaseModel):
    model: str
    domain_knowledge_used: bool | None
    mapping_metrics: MappingMetrics
    category_accuracy: dict[str, CategoryAccuracy]
    mapping_results: list[MappingResult]
    unmapped_sources: list[str]
    value_metrics: ValueMetrics | None
    # PARKED(schema): schema_metrics: SchemaMetrics | None
    warnings: list[EvaluationWarning]
    success_criteria: SuccessCriteria
    value_success_criteria: SuccessCriteria | None
    processing: ProcessingMetrics | None
    timing: EvaluationTiming

class BackendData(BaseModel):
    model: str
    domain: BackendDomain | None = None
    mappings: list[Mapping]
    # PARKED(schema): proposed_schema: ProposedSchema | None = None
    normalized: BackendNormalized | None = None
    time: BackendTime | None = None
    tokens: BackendTokens | None = None
    summary: BackendSummary | None = None

class BackendResponse(BaseModel):
    data: BackendData