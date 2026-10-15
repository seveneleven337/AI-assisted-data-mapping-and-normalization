"""
A client for interacting with the Gemini LLM API, it reads the API key and model from environment variables and provides a method to propose normalization based on a given prompt.
"""


from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.genai.response.models import NormalizationProposal


class LLMError(RuntimeError):
    """Raised when the language model cannot produce a valid proposal."""


class LLMRateLimitError(LLMError):
    """Raised when the language model rate limit has been reached."""


class GeminiClient:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("A Gemini API key is required.")

        self.model = model
        self._client = genai.Client(api_key=api_key)

    async def propose(self, prompt: str) -> NormalizationProposal:
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=(
                NormalizationProposal.model_json_schema()
            ),
        )

        try:
            response = await self._client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
        except errors.APIError as exc:
            if exc.code == 429:
                raise LLMRateLimitError(
                    "Gemini rate limit reached. Try again later."
                ) from exc

            raise LLMError(
                f"Gemini request failed: {exc}"
            ) from exc

        if not response.text:
            raise LLMError("Gemini returned an empty response.")

        try:
            return NormalizationProposal.model_validate_json(
                response.text
            )
        except ValidationError as exc:
            raise LLMError(
                "Gemini response does not match the response schema."
            ) from exc