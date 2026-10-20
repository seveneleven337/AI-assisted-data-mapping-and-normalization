"""
API route that only builds the prompt and returns it, without calling Gemini.
This is what /analyze used to do. It is useful for checking what Gemini would
receive without spending API quota.
"""


from fastapi import APIRouter, File, Form, UploadFile

from app.api.pipeline import prepare_input
from app.api.response import APIResponse
from app.core.config import settings


router = APIRouter()


"""
Builds a prompt from our uploaded CSV, it is for development purposes, the frontend should not call this. 
"""
# @router.post("/prompt")
# async def prompt(
#     file: UploadFile = File(...),
#     domain: str | None = Form(default=None),
#     context: str | None = Form(
#         default=None,
#         max_length=settings.MAX_CONTEXT_LENGTH,
#     ),
# ) -> APIResponse:
#     prepared = await prepare_input(file, domain, context)

#     return APIResponse.success(
#         message="Prompt built.",
#         data={
#             "prompt": prepared.prompt,
#         },
#     )
