"""
A pipeline for building a prompt for the language model. This was originally in the analyze route so I moved it to a separate file for organizations.
It also returns the parsed table, so the analyze route can show the result against the original rows.
`read_table` only checks and parses the uploaded file, for routes that do not need a prompt.
"""


from dataclasses import dataclass

from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.genai.prompts.builder import PromptBuilder
from app.genai.representation.serializer import (
    AIRepresentationSerializer,
)
from app.preprocessing.csv.ingestion import (
    CSVIngestionError,
    CSVIngestionService,
)
from app.preprocessing.csv.models import CSVTable
from app.preprocessing.domain.registry import (
    get_domain_knowledge,
    normalize_domain,
)
from app.preprocessing.patterns.detector import PatternDetector
from app.preprocessing.profiling.profiler import ColumnProfiler
from app.preprocessing.representation.builder import (
    TableRepresentationBuilder,
)


@dataclass(frozen=True)
class PreparedInput:
    table: CSVTable
    prompt: str
    # The domain as used in the prompt, or None when none was sent.
    domain: str | None = None
    # Whether the domain has built-in knowledge, so its dictionary was added
    # to the prompt.
    has_domain_knowledge: bool = False


async def read_table(file: UploadFile) -> CSVTable:
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A file is required. Choose a CSV file to upload.",
        )

    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail=(
                "Only CSV files are supported. Choose a file that ends "
                "in .csv."
            ),
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # One byte more than the limit is enough to know the file is too large,
    # without reading all of it into memory.
    content = await file.read(max_bytes + 1)

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=(
                "File is too large. The maximum size is "
                f"{settings.MAX_UPLOAD_SIZE_MB} MB. Upload a smaller file."
            ),
        )

    ingestion_service = CSVIngestionService()

    try:
        return ingestion_service.ingest(content)
    except CSVIngestionError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


async def prepare_input(
    file: UploadFile,
    domain: str | None,
    context: str | None = None,
) -> PreparedInput:
    table = await read_table(file)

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

    normalized_domain = normalize_domain(domain)
    domain_knowledge = get_domain_knowledge(normalized_domain)

    serializer = AIRepresentationSerializer()
    ai_representation = serializer.serialize(
        table=table_representation,
        domain=normalized_domain,
        domain_knowledge=domain_knowledge,
        user_context=context,
    )

    prompt_builder = PromptBuilder()

    return PreparedInput(
        table=table,
        prompt=prompt_builder.build(ai_representation),
        domain=normalized_domain,
        has_domain_knowledge=domain_knowledge is not None,
    )