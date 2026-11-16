from datetime import datetime
from pydantic import BaseModel
from app.models.evaluation import GroundTruthItem

class GroundTruthFile(BaseModel):
    items: list[GroundTruthItem]
    columns: list[str]                # canonical target names, in file order
    rows: list[dict[str, str]]        # clean values keyed by canonical name
    formats: dict[str, str] = {}      # source name -> format spec; columns without one are not checked

class GroundTruthSummary(BaseModel):
    ground_truth_id: str
    expires_at: datetime
    columns: list[str]
    sources: list[str]
    categories: dict[str, int]
    value_rows: int
    has_values: bool
    formats: dict[str, str]