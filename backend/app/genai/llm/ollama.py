
"""
Asynchronous client for generating normalization proposals with Ollama.
"""

from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.genai.response.models import NormalizationProposal


class LLMError(RuntimeError):
    """Raised when the language model cannot produce a valid proposal."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


class LLMRateLimitError(LLMError):
    """Raised when the language model rate limit has been reached."""


@dataclass(frozen=True)
class TokenUsage:
    prompt: int
    response: int
    thinking: int
    total: int


@dataclass(frozen=True)
class ProposalResult:
    proposal: NormalizationProposal
    tokens: TokenUsage | None


class OllamaClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        num_ctx: int = 8192,
        temperature: float = 0.1,
        top_p: float = 0.9,
        repeat_penalty: float = 1.1,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.num_ctx = num_ctx
        self.temperature = temperature
        self.top_p = top_p
        self.repeat_penalty = repeat_penalty
        self._transport = transport

    async def propose(self, prompt: str) -> ProposalResult:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "stream": False,
            "think": False,
            "format": NormalizationProposal.model_json_schema(),
            "options": {
                "num_ctx": self.num_ctx,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "repeat_penalty": self.repeat_penalty,
            },
        }

        try:
            async with httpx.AsyncClient(
                timeout=None,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )

        except httpx.RequestError as exc:
            raise LLMError(
                "Could not connect to Ollama. Check that Ollama is running "
                "and that OLLAMA_BASE_URL is reachable from the backend."
            ) from exc

        if response.is_error:
            raise self._http_error(response)

        try:
            body = response.json()
        except ValueError as exc:
            raise LLMError(
                "Ollama returned an invalid JSON response."
            ) from exc

        if not isinstance(body, dict):
            raise LLMError(
                "Ollama returned an invalid response structure."
            )

        message = body.get("message")

        if not isinstance(message, dict):
            raise LLMError(
                "Ollama returned an invalid chat message."
            )

        response_text = message.get("content")

        if not isinstance(response_text, str) or not response_text.strip():
            thinking = message.get("thinking")

            details = {
                "done_reason": body.get("done_reason"),
                "prompt_eval_count": body.get("prompt_eval_count"),
                "eval_count": body.get("eval_count"),
                "thinking_length": (
                    len(thinking) if isinstance(thinking, str) else 0
                ),
                "message_keys": list(message.keys()),
            }

            raise LLMError(
                f"Ollama returned an empty response. Details: {details}"
            )

        try:
            proposal = NormalizationProposal.model_validate_json(
                response_text
            )
        except ValidationError as exc:
            raise LLMError(
                "Ollama response does not match the response schema. "
                f"Validation errors: {exc.errors(include_input=False)}"
            ) from exc

        return ProposalResult(
            proposal=proposal,
            tokens=_token_usage(body),
        )

    @staticmethod
    def _http_error(response: httpx.Response) -> LLMError:
        try:
            body = response.json()
            message = body.get("error") if isinstance(body, dict) else None
        except ValueError:
            message = None

        if not isinstance(message, str) or not message.strip():
            message = (
                f"Ollama request failed with HTTP {response.status_code}."
            )

        if response.status_code == 429:
            return LLMRateLimitError(
                message,
                code=response.status_code,
            )

        return LLMError(
            message,
            code=response.status_code,
        )


def _token_usage(body: dict[str, object]) -> TokenUsage | None:
    prompt_count = body.get("prompt_eval_count")
    response_count = body.get("eval_count")

    if prompt_count is None and response_count is None:
        return None

    prompt = _as_token_count(prompt_count)
    response = _as_token_count(response_count)

    return TokenUsage(
        prompt=prompt,
        response=response,
        thinking=0,
        total=prompt + response,
    )


def _as_token_count(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return max(value, 0)

    return 0
