from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from app.models.ground_truth import GroundTruthSummary
from app.services.ground_truth_file import MAX_BYTES, parse_ground_truth_file
from app.services.ground_truth_store import StoredGroundTruth, store

router = APIRouter(prefix="/ground-truth", tags=["Ground truth"])


def _summary(stored: StoredGroundTruth) -> GroundTruthSummary:
    d = stored.data
    return GroundTruthSummary(
        ground_truth_id=stored.id,
        expires_at=datetime.fromtimestamp(stored.expires_at, tz=timezone.utc),
        columns=d.columns,
        sources=[i.source_field for i in d.items],
        categories=dict(Counter(i.difficulty_category for i in d.items)),
        value_rows=len(d.rows),
        has_values=bool(d.rows),
        formats=d.formats,
    )


@router.post("", status_code=201, response_model=GroundTruthSummary)
async def upload_ground_truth(
    file: UploadFile = File(..., description="Ground truth CSV: source / accepted_names / category / format rows, then value rows"),
) -> GroundTruthSummary:
    content = await file.read(MAX_BYTES + 1)   # never read more than the limit plus one byte
    try:
        data = parse_ground_truth_file(content)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return _summary(store.save(data))


@router.get("/{ground_truth_id}", response_model=GroundTruthSummary)
def get_ground_truth(ground_truth_id: str) -> GroundTruthSummary:
    stored = store.get(ground_truth_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Ground truth not found or expired")
    return _summary(stored)


@router.delete("/{ground_truth_id}", status_code=204)
def delete_ground_truth(ground_truth_id: str) -> Response:
    if not store.delete(ground_truth_id):
        raise HTTPException(status_code=404, detail="Ground truth not found or expired")
    return Response(status_code=204)