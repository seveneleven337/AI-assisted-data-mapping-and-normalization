from fastapi import APIRouter, HTTPException, Query

from app.models.evaluation import BackendResponse, EvaluationResponse
from app.services.evaluation import run_evaluation
from app.services.ground_truth_store import store as ground_truth_store
from app.services.response_store import response_store

router = APIRouter()

GT_QUERY = Query(..., description="ID returned by POST /ground-truth")
RESPONSE_QUERY = Query(..., description="ID returned by POST /backend-responses")


@router.post(
    "/evaluate",
    tags=["Evaluation"],
    response_model=EvaluationResponse,
    responses={404: {"description": "Ground truth not found or expired"}},
)
def evaluate(backend: BackendResponse, ground_truth_id: str = GT_QUERY) -> EvaluationResponse:
    stored = ground_truth_store.get(ground_truth_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Ground truth not found or expired")
    return run_evaluation(backend, stored.data)


@router.post(
    "/evaluate-offline",
    tags=["Evaluation"],
    response_model=EvaluationResponse,
    responses={404: {"description": "Ground truth or backend response not found or expired"}},
)
def evaluate_offline(
    ground_truth_id: str = GT_QUERY,
    response_id: str = RESPONSE_QUERY,
) -> EvaluationResponse:
    ground_truth = ground_truth_store.get(ground_truth_id)
    if ground_truth is None:
        raise HTTPException(status_code=404, detail="Ground truth not found or expired")
    backend = response_store.get(response_id)
    if backend is None:
        raise HTTPException(status_code=404, detail="Backend response not found or expired")
    return run_evaluation(backend.data, ground_truth.data)