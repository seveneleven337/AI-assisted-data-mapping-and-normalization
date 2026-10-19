from pydantic import BaseModel, Field

class DatasetMetadata(BaseModel):
    rows: int
    columns: int
    category: str

class GroundTruthItem(BaseModel):
    source_field: str
    ground_truth_schema_field: str
    difficulty_category: str

class Mapping(BaseModel):
    source: str
    target: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str | None = None

class ProposedField(BaseModel):
    name: str
    description: str | None = None

class Timing(BaseModel):
    dataset_processing_ms: int | None = None
    schema_generation_ms: int | None = None
    mapping_generation_ms: int | None = None

class EvaluationRequest(BaseModel):
    dataset_id: str
    model: str
    domain: str | None = None
    dataset_metadata: DatasetMetadata
    ground_truth_schema: list[GroundTruthItem]
    proposed_schema: list[ProposedField] | None = None
    mappings: list[Mapping]
    timing: Timing | None = None