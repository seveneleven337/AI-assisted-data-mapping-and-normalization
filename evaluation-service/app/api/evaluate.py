from fastapi import APIRouter, HTTPException

from app.models.evaluation import EvaluationRequest
from app.services.common import build_truth
from app.services.coverage import calculate_coverage
from app.services.ground_truth import load_ground_truth
from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from app.services.human_review import calculate_review_rate
from app.services.mapping_accuracy import calculate_mapping_accuracy

router = APIRouter()

@router.post("/evaluate", tags=["Evaluation"])
def evaluate(request: EvaluationRequest) -> dict:
    try:
        truth = build_truth(load_ground_truth(request.dataset_id))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"No ground truth for '{request.dataset_id}'")
    return {
        "dataset_id": request.dataset_id,
        "model": request.model,
        "domain": request.domain,
        "mapping_metrics": {
            "mapping_accuracy": calculate_mapping_accuracy(request.mappings, truth),
            "coverage": calculate_coverage(request.mappings, truth),
            "high_confidence_accuracy": calculate_high_confidence_accuracy(request.mappings, truth),
            "human_review_rate": calculate_review_rate(request.mappings),
        },
    }