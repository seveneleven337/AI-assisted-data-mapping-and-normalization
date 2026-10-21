from fastapi import APIRouter

from app.models.evaluation import BackendResponse, EvaluationResponse, MappingMetrics
from app.services.common import build_truth
from app.services.coverage import calculate_coverage
from app.services.ground_truth import load_ground_truth
from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from app.services.human_review import calculate_review_rate
from app.services.mapping_accuracy import calculate_mapping_accuracy

router = APIRouter()


@router.post("/evaluate", tags=["Evaluation"], response_model=EvaluationResponse)
def evaluate(backend: BackendResponse) -> EvaluationResponse:
    mappings = backend.data.mappings
    truth = build_truth(load_ground_truth())
    return EvaluationResponse(
        model=backend.data.model,
        mapping_metrics=MappingMetrics(
            mapping_accuracy=calculate_mapping_accuracy(mappings, truth),
            coverage=calculate_coverage(mappings, truth),
            high_confidence_accuracy=calculate_high_confidence_accuracy(mappings, truth),
            human_review_rate=calculate_review_rate(mappings),
        ),
    )