from urllib import response

from fastapi import APIRouter, HTTPException, Query
import time

from app.models.evaluation import BackendResponse, EvaluationResponse, EvaluationTiming, MappingMetrics, SchemaMetrics
from app.services.category_accuracy import calculate_category_accuracy
from app.services.common import build_truth, build_categories
from app.services.coverage import calculate_coverage
from app.services.ground_truth_store import store
from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from app.services.human_review import calculate_review_rate
from app.services.mapping_accuracy import calculate_mapping_accuracy
from app.services.mapping_results import build_mapping_results
from app.services.unmapped_sources import find_unmapped_sources
from app.services.schema_consistency import calculate_schema_consistency
from app.services.schema_proposal_accuracy import calculate_schema_proposal_accuracy
from app.services.schema_category_accuracy import calculate_schema_category_accuracy

router = APIRouter()


@router.post(
    "/evaluate",
    tags=["Evaluation"],
    response_model=EvaluationResponse,
    responses={404: {"description": "Ground truth not found or expired"}},
)
def evaluate(
    backend: BackendResponse,
    ground_truth_id: str = Query(..., description="ID returned by POST /ground-truth"),
) -> EvaluationResponse:
    started = time.perf_counter()
    stored = store.get(ground_truth_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Ground truth not found or expired")

    mappings = backend.data.mappings
    items = stored.data.items
    truth = build_truth(items)
    categories = build_categories(items)
    schema = backend.data.proposed_schema
    schema_metrics = None
    if schema is not None:
        proposal = calculate_schema_proposal_accuracy(schema, truth)
        schema_metrics = SchemaMetrics(
            proposal_accuracy=proposal,
            consistency=calculate_schema_consistency(mappings, schema),
            category_accuracy=calculate_schema_category_accuracy(proposal.field_results, categories),
        )
    response = EvaluationResponse(
        model=backend.data.model,
        mapping_metrics=MappingMetrics(
            mapping_accuracy=calculate_mapping_accuracy(mappings, truth),
            coverage=calculate_coverage(mappings, truth),
            high_confidence_accuracy=calculate_high_confidence_accuracy(mappings, truth),
            human_review_rate=calculate_review_rate(mappings),
        ),
        category_accuracy=calculate_category_accuracy(mappings, truth, categories),
        mapping_results=build_mapping_results(mappings, truth, categories),
        unmapped_sources=find_unmapped_sources(mappings, truth),
        schema_metrics=schema_metrics,
        timing=EvaluationTiming(evaluation_ms=0.0),  # placeholder, set below
    )
    response.timing.evaluation_ms = round((time.perf_counter() - started) * 1000, 3)
    return response