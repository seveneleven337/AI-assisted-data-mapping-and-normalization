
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

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.api.pipeline import prepare_input
from app.api.response import APIResponse
from app.core.config import settings
from app.core.download_store import save_normalized_data
from app.genai.llm.gemini import GeminiClient, LLMError
from app.postprocessing.normalizer import normalize_table
from app.postprocessing.report import build_report, format_report

logger = logging.getLogger(__name__)
router = APIRouter()


@lru_cache
def _create_gemini_client(api_key: str, model: str) -> GeminiClient:
    return GeminiClient(api_key=api_key, model=model)


def get_gemini_client() -> GeminiClient:
    # A dependency cannot return a response, so it raises; the exception
    # handler sends it as an APIResponse.
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Gemini is not configured. Set GEMINI_API_KEY.",
        )

    return _create_gemini_client(
        settings.GEMINI_API_KEY,
        settings.GEMINI_MODEL,
    )


@router.post("/analyze", response_model=APIResponse)
async def analyze(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
    context: str | None = Form(
        default=None,
        max_length=settings.MAX_CONTEXT_LENGTH,
    ),
    client: GeminiClient = Depends(get_gemini_client),
) -> APIResponse | JSONResponse:
    started = perf_counter()
    prepared = await prepare_input(file, domain, context)
    prompt_sent = perf_counter()

    try:
        result = await client.propose(prepared.prompt)
    except LLMError as exc:
        logger.warning(
            "Gemini analysis failed: %s",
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
        "gemini_ms": _elapsed_ms(prompt_sent, answered),
        "postprocessing_ms": _elapsed_ms(answered, finished),
    }

    # The tokens Gemini counted for generating the proposal.
    report["tokens"] = asdict(result.tokens) if result.tokens else None

    # The domain as used in the prompt. An empty domain counts as not sent.
    report["domain"] = {
        "sent": prepared.domain is not None,
        "name": prepared.domain,
        "has_knowledge": prepared.has_domain_knowledge,
    }

    response = APIResponse.success(
        message="Normalization proposal created.",
        data=report,
    )

    # Save the normalized table so it can be downloaded without a request
    # body, with this response for the download's metadata. The response is
    # saved before its download_id exists, so /normalize adds the id to it.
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
