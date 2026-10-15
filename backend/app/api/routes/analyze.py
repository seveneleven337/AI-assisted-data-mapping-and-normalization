
"""
API routes for the analysis endpoint. Same as OG, just moved the prompt builder to a separate file.
"""


from fastapi import APIRouter, File, Form, UploadFile

from app.api.pipeline import build_prompt    # The OG prompt builder is now here


router = APIRouter()


@router.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    domain: str | None = Form(default=None),
) -> dict[str, str]:
    prompt = await build_prompt(file, domain)

    return {
        "prompt": prompt,
    }