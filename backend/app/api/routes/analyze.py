from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.genai.prompts.builder import PromptBuilder
from app.genai.representation.serializer import (
    AIRepresentationSerializer,
)
from app.preprocessing.csv.ingestion import (
    CSVIngestionError,
    CSVIngestionService,
)
from app.preprocessing.domain.registry import (
    get_domain_knowledge,
)
from app.preprocessing.patterns.detector import PatternDetector
from app.preprocessing.profiling.profiler import ColumnProfiler
from app.preprocessing.representation.builder import (
    TableRepresentationBuilder,
)


router = APIRouter()


@router.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
) -> dict[str, str]:
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A file is required.",
        )

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported.",
        )

    content = await file.read()

    ingestion_service = CSVIngestionService()

    try:
        table = ingestion_service.ingest(content)
    except CSVIngestionError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    profiler = ColumnProfiler()
    profiles = profiler.profile(table)

    pattern_detector = PatternDetector()
    patterns = pattern_detector.detect(table)

    representation_builder = TableRepresentationBuilder()
    table_representation = representation_builder.build(
        profiles=profiles,
        patterns=patterns,
        row_count=len(table.rows),
    )

    domain_knowledge = get_domain_knowledge(domain)

    serializer = AIRepresentationSerializer()
    ai_representation = serializer.serialize(
        table=table_representation,
        domain_knowledge=domain_knowledge,
    )

    prompt_builder = PromptBuilder()
    prompt = prompt_builder.build(ai_representation)

    return {
        "prompt": prompt,
    }