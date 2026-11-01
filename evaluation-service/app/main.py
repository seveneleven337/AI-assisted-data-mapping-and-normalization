from fastapi import FastAPI
from app.api.evaluate import router as evaluate_router
from app.api.ground_truth import router as ground_truth_router
from app.api.backend_responses import router as backend_responses_router


app = FastAPI(
    title="Evaluation Service",
    description=(
        "Service for evaluating and comparing "
        "the Data Normalization Engine."
    ),
    version="0.1.0",
)


app.include_router(evaluate_router)
app.include_router(ground_truth_router)
app.include_router(backend_responses_router)

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}