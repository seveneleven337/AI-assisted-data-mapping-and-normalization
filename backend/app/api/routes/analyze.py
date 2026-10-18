"""
API route for the analysis endpoint. It builds the prompt from the uploaded CSV,
asks Gemini for a normalization proposal and returns it as a report: the
proposed schema, the mappings with confidence and reasons, warnings and a
preview. The prompt alone is available from the new /prompt.
"""


import logging
from functools import lru_cache

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.pipeline import prepare_input
from app.api.response import APIResponse
from app.core.config import settings
from app.genai.llm.gemini import (
    GeminiClient,
    LLMError,
    LLMRateLimitError,
)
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
    prepared = await prepare_input(file, domain, context)

    try:
        proposal = await client.propose(prepared.prompt)
    except LLMRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
        ) from exc
    except LLMError as exc:
        # The technical details go to the server log, not to the user.
        logger.warning("Gemini analysis failed: %s", exc)

        raise HTTPException(
            status_code=502,
            detail="The AI analysis failed. Try again in a moment.",
        ) from exc

    # Temporary: show the result in the server terminal until there is a
    # proper output. flush=True so it appears in docker logs right away.
    print(
        format_report(prepared.table, proposal, client.model),
        flush=True,
    )

    return APIResponse.success(
        message="Normalization proposal created.",
        data=build_report(prepared.table, proposal, client.model),
    )
