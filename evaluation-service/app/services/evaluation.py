# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

import time

from app.models.evaluation import (
    BackendResponse, EvaluationResponse, EvaluationTiming, MappingMetrics,
)
from app.models.ground_truth import GroundTruthFile
from app.services.category_accuracy import calculate_category_accuracy
from app.services.common import build_categories, build_truth
from app.services.coverage import calculate_coverage
from app.services.domain import domain_knowledge_used
from app.services.high_confidence_accuracy import calculate_high_confidence_accuracy
from app.services.human_review import calculate_review_rate
from app.services.mapping_accuracy import calculate_mapping_accuracy
from app.services.mapping_results import build_mapping_results
from app.services.processing import build_processing
# from app.services.schema_category_accuracy import calculate_schema_category_accuracy
# from app.services.schema_consistency import calculate_schema_consistency
# from app.services.schema_proposal_accuracy import calculate_schema_proposal_accuracy
from app.services.success_criteria import evaluate_success_criteria
from app.services.unmapped_sources import find_unmapped_sources
from app.services.value_metrics import build_value_metrics
from app.services.value_success_criteria import evaluate_value_success_criteria
from app.services.warnings import build_warnings


def run_evaluation(backend: BackendResponse, ground_truth: GroundTruthFile) -> EvaluationResponse:
    started = time.perf_counter()

    mappings = backend.data.mappings
    truth = build_truth(ground_truth.items)
    categories = build_categories(ground_truth.items)

    # schema = backend.data.proposed_schema
    # schema_metrics = None
    # if schema is not None:
    #     proposal = calculate_schema_proposal_accuracy(schema, truth)
    #     schema_metrics = SchemaMetrics(
    #         proposal_accuracy=proposal,
    #         consistency=calculate_schema_consistency(mappings, schema),
    #         category_accuracy=calculate_schema_category_accuracy(proposal.field_results, categories),
    #     )

    mapping_metrics = MappingMetrics(
        mapping_accuracy=calculate_mapping_accuracy(mappings, truth),
        coverage=calculate_coverage(mappings, truth),
        high_confidence_accuracy=calculate_high_confidence_accuracy(mappings, truth),
        human_review_rate=calculate_review_rate(mappings),
    )

    value_metrics = build_value_metrics(backend.data, ground_truth, truth)

    response = EvaluationResponse(
        model=backend.data.model,
        domain_knowledge_used=domain_knowledge_used(backend.data.domain),
        mapping_metrics=mapping_metrics,
        category_accuracy=calculate_category_accuracy(mappings, truth, categories),
        mapping_results=build_mapping_results(mappings, truth, categories),
        unmapped_sources=find_unmapped_sources(mappings, truth),
        value_metrics=value_metrics,
        value_success_criteria=evaluate_value_success_criteria(value_metrics),
        # schema_metrics=schema_metrics,
        warnings=build_warnings(mappings, truth),
        success_criteria=evaluate_success_criteria(mapping_metrics, mappings, truth),
        processing=build_processing(backend.data),
        timing=EvaluationTiming(evaluation_ms=0.0),
    )
    response.timing.evaluation_ms = round((time.perf_counter() - started) * 1000, 3)
    return response