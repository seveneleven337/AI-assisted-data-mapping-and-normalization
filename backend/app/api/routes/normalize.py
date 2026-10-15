from functools import lru_cache

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.pipeline import build_prompt
from app.core.config import settings
from app.genai.llm.gemini import (
    GeminiClient,
    LLMError,
    LLMRateLimitError,
)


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


@router.post("/normalize")
async def normalize(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
    client: GeminiClient = Depends(get_gemini_client),
) -> dict[str, object]:
    prompt = await build_prompt(file, domain)

    try:
        proposal = await client.propose(prompt)
    except LLMRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
        ) from exc
    except LLMError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    return {
        "model": client.model,
        "proposal": proposal.model_dump(),
    }