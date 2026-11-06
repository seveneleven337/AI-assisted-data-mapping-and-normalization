# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

from datetime import datetime

from pydantic import BaseModel


class BackendResponseSummary(BaseModel):
    response_id: str
    expires_at: datetime
    model: str
    mapping_count: int
    sources: list[str]
    # has_proposed_schema: bool