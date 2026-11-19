
"""
API route for the analysis endpoint.

It analyzes the uploaded CSV, normalizes its values and returns a report.
The normalized table is also stored temporarily so that /normalize can
download it without requiring the client to send the table again.
"""

import logging
from dataclasses import asdict
from functools import lru_cache
from time import perf_counter

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import JSONResponse

from app.api.pipeline import prepare_input
from app.api.response import APIResponse
from app.core.config import settings
from app.core.download_store import save_normalized_data
from app.genai.llm.ollama import LLMError, OllamaClient
from app.postprocessing.normalizer import normalize_table
from app.postprocessing.report import build_report, format_report

logger = logging.getLogger(__name__)
router = APIRouter()


@lru_cache
def _create_ollama_client(
    base_url: str,
    model: str,
    num_ctx: int,
    temperature: float,
    top_p: float,
    repeat_penalty: float,
) -> OllamaClient:
    return OllamaClient(
        base_url=base_url,
        model=model,
        num_ctx=num_ctx,
        temperature=temperature,
        top_p=top_p,
        repeat_penalty=repeat_penalty,
    )


def get_ollama_client() -> OllamaClient:
    return _create_ollama_client(
        settings.OLLAMA_BASE_URL,
        settings.OLLAMA_MODEL,
        settings.OLLAMA_NUM_CTX,
        settings.OLLAMA_TEMPERATURE,
        settings.OLLAMA_TOP_P,
        settings.OLLAMA_REPEAT_PENALTY,
    )


@router.post("/analyze", response_model=APIResponse)
async def analyze(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
    context: str | None = Form(
        default=None,
        max_length=settings.MAX_CONTEXT_LENGTH,
    ),
    client: OllamaClient = Depends(get_ollama_client),
) -> APIResponse | JSONResponse:
    started = perf_counter()
    prepared = await prepare_input(file, domain, context)
    prompt_sent = perf_counter()

    try:
        result = await client.propose(prepared.prompt)
    except LLMError as exc:
        logger.warning(
            "LLM analysis failed: %s",
            exc.__cause__ or exc,
        )
        return APIResponse.error(
            code=_error_status(exc),
            message=str(exc),
        ).to_json_response()

    answered = perf_counter()
    proposal = result.proposal
    normalized = normalize_table(prepared.table, proposal)
    report = build_report(
        prepared.table,
        proposal,
        normalized,
        client.model,
    )
    finished = perf_counter()

    print(
        format_report(
            prepared.table,
            proposal,
            normalized,
            client.model,
        ),
        flush=True,
    )

    report["time"] = {
        "preprocessing_ms": _elapsed_ms(started, prompt_sent),
        # Legacy response key retained for frontend compatibility.
        "gemini_ms": _elapsed_ms(prompt_sent, answered),
        "postprocessing_ms": _elapsed_ms(answered, finished),
    }

    report["tokens"] = asdict(result.tokens) if result.tokens else None

    report["domain"] = {
        "sent": prepared.domain is not None,
        "name": prepared.domain,
        "has_knowledge": prepared.has_domain_knowledge,
    }

    response = APIResponse.success(
        message="Normalization proposal created.",
        data=report,
    )

    normalized_table = report["normalized"]
    download_id = save_normalized_data(
        columns=normalized_table["columns"],
        rows=normalized_table["rows"],
        filename=file.filename,
        analysis=response.model_dump_json(),
    )
    response.data["download_id"] = download_id

    return response


def _elapsed_ms(start: float, end: float) -> int:
    return round((end - start) * 1000)


def _error_status(exc: LLMError) -> int:
    if exc.code in {429, 503}:
        return exc.code
    return 502
