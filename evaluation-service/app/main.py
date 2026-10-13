from fastapi import FastAPI

app = FastAPI(
    title="Evaluation Service",
    description=(
        "Service for evaluating and comparing "
        "the Data Normalization Engine."
    ),
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}