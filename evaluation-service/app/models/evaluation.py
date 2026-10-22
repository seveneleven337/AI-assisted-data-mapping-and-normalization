from pydantic import BaseModel, Field

class CategoryAccuracy(BaseModel):
    accuracy: float | None   # None when the AI mapped nothing in this category
    correct: int
    total: int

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

class EvaluationResponse(BaseModel):
    model: str
    mapping_metrics: MappingMetrics
    category_accuracy: dict[str, CategoryAccuracy]
    mapping_results: list[MappingResult]
    unmapped_sources: list[str]

class BackendData(BaseModel):
    model: str
    mappings: list[Mapping]

class BackendResponse(BaseModel):
    data: BackendData