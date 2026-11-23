# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from app.models.backend_upload import BackendResponseSummary
from app.services.backend_response_file import MAX_XLSX_BYTES, parse_backend_response
from app.services.response_store import StoredBackendResponse, response_store

router = APIRouter(prefix="/backend-responses", tags=["Backend responses"])


def _summary(stored: StoredBackendResponse) -> BackendResponseSummary:
    d = stored.data.data
    return BackendResponseSummary(
        response_id=stored.id,
        expires_at=datetime.fromtimestamp(stored.expires_at, tz=timezone.utc),
        model=d.model,
        mapping_count=len(d.mappings),
        sources=[m.source for m in d.mappings],
        # has_proposed_schema=d.proposed_schema is not None,
    )


@router.post("", status_code=201, response_model=BackendResponseSummary)
async def upload_backend_response(
    file: UploadFile = File(..., description="Backend response: the downloaded .json, or the .xlsx with embedded JSON"),
) -> BackendResponseSummary:
    content = await file.read(MAX_XLSX_BYTES + 1)   # never read more than the limit plus one byte
    try:
        parsed = parse_backend_response(content)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return _summary(response_store.save(parsed))


@router.get("/{response_id}", response_model=BackendResponseSummary)
def get_backend_response(response_id: str) -> BackendResponseSummary:
    stored = response_store.get(response_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Backend response not found or expired")
    return _summary(stored)


@router.delete("/{response_id}", status_code=204)
def delete_backend_response(response_id: str) -> Response:
    if not response_store.delete(response_id):
        raise HTTPException(status_code=404, detail="Backend response not found or expired")
    return Response(status_code=204)