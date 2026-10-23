"""
API route for the analysis endpoint. It builds the prompt from the uploaded CSV,
asks Gemini for a normalization proposal in one call, normalizes every value
in the backend using that proposal and returns it as a report: the mappings
combined with the proposed schema (dtype and description of each target
field), with confidence and reasons, warnings and the normalized table.
The report ends with the time spent on preprocessing, on waiting for Gemini
and on postprocessing, in milliseconds. If Gemini fails, the error response
carries Gemini's own message. The prompt alone is available from the new
/prompt.
"""


import logging
from functools import lru_cache
from time import perf_counter

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.pipeline import prepare_input
from app.api.response import APIResponse
from app.core.config import settings
from app.genai.llm.gemini import GeminiClient, LLMError
from app.postprocessing.normalizer import normalize_table
from app.postprocessing.report import build_report, format_report


logger = logging.getLogger(__name__)

router = APIRouter()


@lru_cache
def _create_gemini_client(api_key: str, model: str) -> GeminiClient:
    return GeminiClient(api_key=api_key, model=model)


def get_gemini_client() -> GeminiClient:
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Gemini is not configured. Set GEMINI_API_KEY.",
        )

    return _create_gemini_client(
        settings.GEMINI_API_KEY,
        settings.GEMINI_MODEL,
    )


@router.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
    context: str | None = Form(
        default=None,
        max_length=settings.MAX_CONTEXT_LENGTH,
    ),
    client: GeminiClient = Depends(get_gemini_client),
) -> APIResponse:
    started = perf_counter()
    prepared = await prepare_input(file, domain, context)
    prompt_sent = perf_counter()

    try:
        proposal = await client.propose(prepared.prompt)
    except LLMError as exc:
        # The full error goes to the server log. The user gets Gemini's own
        # message, for example that the model is under high demand.
        logger.warning(
            "Gemini analysis failed: %s",
            exc.__cause__ or exc,
        )

        raise HTTPException(
            status_code=_error_status(exc),
            detail=str(exc),
        ) from exc

    answered = perf_counter()

    normalized = normalize_table(prepared.table, proposal)
    report = build_report(
        prepared.table,
        proposal,
        normalized,
        client.model,
    )

    finished = perf_counter()

    # Temporary: show the result in the server terminal until there is a
    # proper output. flush=True so it appears in docker logs right away.
    print(
        format_report(prepared.table, proposal, normalized, client.model),
        flush=True,
    )

    # Preprocessing covers reading the CSV up to the finished prompt. The
    # Gemini time runs from sending the prompt until the answer is parsed.
    # Postprocessing covers normalizing the values and building the report.
    report["time"] = {
        "preprocessing_ms": _elapsed_ms(started, prompt_sent),
        "gemini_ms": _elapsed_ms(prompt_sent, answered),
        "postprocessing_ms": _elapsed_ms(answered, finished),
    }

    return APIResponse.success(
        message="Normalization proposal created.",
        data=report,
    )


def _elapsed_ms(start: float, end: float) -> int:
    return round((end - start) * 1000)


def _error_status(exc: LLMError) -> int:
    # Rate limits (429) and overload (503) keep Gemini's status code, so the
    # UI knows waiting and trying again can help. Anything else is reported
    # as 502, because the error is in the AI service, not in the upload.
    if exc.code in {429, 503}:
        return exc.code

    return 502
