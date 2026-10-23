from fastapi import APIRouter

from app.models.evaluation import BackendResponse, EvaluationResponse, MappingMetrics, SchemaMetrics
from app.services.category_accuracy import calculate_category_accuracy
from app.services.common import build_truth, build_categories
from app.services.coverage import calculate_coverage
from app.services.ground_truth import load_ground_truth
from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from app.services.human_review import calculate_review_rate
from app.services.mapping_accuracy import calculate_mapping_accuracy
from app.services.mapping_results import build_mapping_results
from app.services.unmapped_sources import find_unmapped_sources
from app.services.schema_consistency import calculate_schema_consistency
from app.services.schema_proposal_accuracy import calculate_schema_proposal_accuracy
from app.services.schema_category_accuracy import calculate_schema_category_accuracy

router = APIRouter()


@router.post("/evaluate", tags=["Evaluation"], response_model=EvaluationResponse)
def evaluate(backend: BackendResponse) -> EvaluationResponse:
    mappings = backend.data.mappings
    items = load_ground_truth()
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
    return EvaluationResponse(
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
    )