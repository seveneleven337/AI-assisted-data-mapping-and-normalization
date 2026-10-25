"""
A client for interacting with the Gemini LLM API, it reads the API key and model from environment variables and provides a method to propose normalization based on a given prompt.
When Gemini answers with an error, the error keeps Gemini's own message and status code, so they can be shown to the user.
The proposal is returned together with the number of tokens Gemini counted for the request.
"""


from dataclasses import dataclass

from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.genai.response.models import NormalizationProposal


class LLMError(RuntimeError):
    """Raised when the language model cannot produce a valid proposal."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        # The HTTP status code Gemini answered with, if the request failed.
        self.code = code


class LLMRateLimitError(LLMError):
    """Raised when the language model rate limit has been reached."""


@dataclass(frozen=True)
class TokenUsage:
    # Thinking tokens are the model's reasoning before it answers. They are
    # billed as output, like the response tokens.
    prompt: int
    response: int
    thinking: int
    total: int


@dataclass(frozen=True)
class ProposalResult:
    proposal: NormalizationProposal
    # None when Gemini does not report its token usage.
    tokens: TokenUsage | None


class GeminiClient:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("A Gemini API key is required.")

        self.model = model
        self._client = genai.Client(api_key=api_key)

    async def propose(self, prompt: str) -> ProposalResult:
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
            # Gemini's own message, for example that the model is under
            # high demand, instead of the raw error with all its details.
            message = exc.message or str(exc)

            if exc.code == 429:
                raise LLMRateLimitError(message, code=exc.code) from exc

            raise LLMError(message, code=exc.code) from exc

        if not response.text:
            raise LLMError("Gemini returned an empty response.")

        try:
            proposal = NormalizationProposal.model_validate_json(
                response.text
            )
        except ValidationError as exc:
            raise LLMError(
                "Gemini response does not match the response schema."
            ) from exc

        return ProposalResult(
            proposal=proposal,
            tokens=_token_usage(response.usage_metadata),
        )


def _token_usage(
    usage: types.GenerateContentResponseUsageMetadata | None,
) -> TokenUsage | None:
    if usage is None:
        return None

    # Gemini leaves out counts that do not apply, for example the thinking
    # tokens of a model that does not think, so they count as 0.
    return TokenUsage(
        prompt=usage.prompt_token_count or 0,
        response=usage.candidates_token_count or 0,
        thinking=usage.thoughts_token_count or 0,
        total=usage.total_token_count or 0,
    )