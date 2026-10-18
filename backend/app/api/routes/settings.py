"""
API route with the settings the UI needs to show: the upload limit, the
context limit, the domains with built-in knowledge and the confidence
threshold, together with a note explaining what confidence means.
"""


from fastapi import APIRouter

from app.api.response import APIResponse
from app.core.config import settings
from app.preprocessing.domain.registry import DOMAIN_KNOWLEDGE


router = APIRouter()


# Wording follows the design document: confidence is AI/system confidence,
# not a calibrated probability.
CONFIDENCE_NOTE = (
    "Confidence is the AI's own estimate, from 0 to 1, of how well a column "
    "matches its suggested field. It is not a measured probability, so 0.95 "
    "does not mean the match is correct 95% of the time."
)


@router.get("/settings")
def get_settings() -> APIResponse:
    return APIResponse.success(
        message="Settings loaded.",
        data={
            "max_file_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "max_file_size_bytes": settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024,
            "max_context_length": settings.MAX_CONTEXT_LENGTH,
            "domains": sorted(DOMAIN_KNOWLEDGE),
            "review_threshold": settings.REVIEW_THRESHOLD,
            "confidence_note": CONFIDENCE_NOTE,
        },
    )
