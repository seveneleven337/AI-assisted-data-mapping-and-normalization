from app.models.evaluation import EvaluationRequest

def to_evaluation_request(backend: dict, dataset_id: str, domain: str | None = None) -> EvaluationRequest:
    data = backend["data"]
    return EvaluationRequest(
        dataset_id=dataset_id,
        model=data["model"],
        domain=domain,
        dataset_metadata={
            "rows": data["preview"]["rows_total"],
            "columns": data["summary"]["source_columns"],
            "category": "hr",
        },
        mappings=data["mappings"],
    )