import asyncio
import json
from types import SimpleNamespace

import pytest
from google.genai import errors, types

from app.genai.llm.gemini import (
    GeminiClient,
    LLMError,
    LLMRateLimitError,
    TokenUsage,
)
from app.genai.response.models import NormalizationProposal


VALID_RESPONSE = {
    "normalized_schema": [
        {
            "name": "email",
            "dtype": "string",
            "text_case": "lower",
            "description": "Email address of the employee.",
        }
    ],
    "mappings": [
        {
            "source_column": "E-mail",
            "target_field": "email",
            "confidence": 0.95,
            "reason": "Values match the email pattern.",
        }
    ],
}


class FakeModels:
    def __init__(
        self,
        text: str | None = None,
        error: Exception | None = None,
        usage: types.GenerateContentResponseUsageMetadata | None = None,
    ) -> None:
        self.text = text
        self.error = error
        self.usage = usage
        self.calls: list[dict[str, object]] = []

    async def generate_content(self, **kwargs: object) -> SimpleNamespace:
        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error

        return SimpleNamespace(text=self.text, usage_metadata=self.usage)


def create_client(models: FakeModels) -> GeminiClient:
    client = GeminiClient(api_key="test-key", model="test-model")
    client._client = SimpleNamespace(
        aio=SimpleNamespace(models=models),
    )

    return client


def test_client_requires_api_key() -> None:
    with pytest.raises(ValueError):
        GeminiClient(api_key="", model="test-model")


def test_propose_returns_validated_proposal() -> None:
    models = FakeModels(text=json.dumps(VALID_RESPONSE))
    client = create_client(models)

    result = asyncio.run(client.propose("test prompt"))

    assert result.proposal == NormalizationProposal.model_validate(
        VALID_RESPONSE
    )


def test_propose_returns_token_usage() -> None:
    usage = types.GenerateContentResponseUsageMetadata(
        prompt_token_count=1200,
        candidates_token_count=300,
        thoughts_token_count=900,
        total_token_count=2400,
    )
    client = create_client(
        FakeModels(text=json.dumps(VALID_RESPONSE), usage=usage)
    )

    result = asyncio.run(client.propose("test prompt"))

    assert result.tokens == TokenUsage(
        prompt=1200,
        response=300,
        thinking=900,
        total=2400,
    )


def test_propose_counts_missing_token_counts_as_zero() -> None:
    # A model that does not think reports no thinking tokens.
    usage = types.GenerateContentResponseUsageMetadata(
        prompt_token_count=1200,
        candidates_token_count=300,
        total_token_count=1500,
    )
    client = create_client(
        FakeModels(text=json.dumps(VALID_RESPONSE), usage=usage)
    )

    result = asyncio.run(client.propose("test prompt"))

    assert result.tokens == TokenUsage(
        prompt=1200,
        response=300,
        thinking=0,
        total=1500,
    )


def test_propose_returns_no_tokens_without_usage() -> None:
    client = create_client(FakeModels(text=json.dumps(VALID_RESPONSE)))

    result = asyncio.run(client.propose("test prompt"))

    assert result.tokens is None


def test_propose_sends_prompt_and_response_schema() -> None:
    models = FakeModels(text=json.dumps(VALID_RESPONSE))
    client = create_client(models)

    asyncio.run(client.propose("test prompt"))

    call = models.calls[0]

    assert call["model"] == "test-model"
    assert call["contents"] == "test prompt"
    assert call["config"].response_mime_type == "application/json"
    assert call["config"].response_json_schema == (
        NormalizationProposal.model_json_schema()
    )


def test_propose_raises_on_api_error() -> None:
    error = errors.APIError(
        code=500,
        response_json={
            "error": {
                "message": "Internal error.",
                "status": "INTERNAL",
            }
        },
    )
    client = create_client(FakeModels(error=error))

    with pytest.raises(LLMError, match="^Internal error.$") as exc_info:
        asyncio.run(client.propose("test prompt"))

    assert exc_info.value.code == 500


def test_propose_keeps_gemini_message_when_overloaded() -> None:
    error = errors.APIError(
        code=503,
        response_json={
            "error": {
                "code": 503,
                "message": (
                    "This model is currently experiencing high demand. "
                    "Spikes in demand are usually temporary. Please try "
                    "again later."
                ),
                "status": "UNAVAILABLE",
            }
        },
    )
    client = create_client(FakeModels(error=error))

    with pytest.raises(LLMError) as exc_info:
        asyncio.run(client.propose("test prompt"))

    assert str(exc_info.value) == (
        "This model is currently experiencing high demand. Spikes in "
        "demand are usually temporary. Please try again later."
    )
    assert exc_info.value.code == 503


def test_propose_raises_rate_limit_error_on_429() -> None:
    error = errors.APIError(
        code=429,
        response_json={
            "error": {
                "message": "Resource has been exhausted.",
                "status": "RESOURCE_EXHAUSTED",
            }
        },
    )
    client = create_client(FakeModels(error=error))

    with pytest.raises(
        LLMRateLimitError,
        match="^Resource has been exhausted.$",
    ) as exc_info:
        asyncio.run(client.propose("test prompt"))

    assert exc_info.value.code == 429


def test_propose_raises_on_empty_response() -> None:
    client = create_client(FakeModels(text=""))

    with pytest.raises(LLMError, match="empty response"):
        asyncio.run(client.propose("test prompt"))


def test_propose_raises_on_response_outside_schema() -> None:
    invalid_response = {
        **VALID_RESPONSE,
        "mappings": [
            {
                **VALID_RESPONSE["mappings"][0],
                "confidence": 1.5,
            }
        ],
    }
    client = create_client(
        FakeModels(text=json.dumps(invalid_response))
    )

    with pytest.raises(LLMError, match="response schema"):
        asyncio.run(client.propose("test prompt"))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("dtype", "currency"),
        ("text_case", "sentence"),
    ],
)
def test_propose_raises_on_values_the_backend_cannot_apply(
    key: str,
    value: str,
) -> None:
    invalid_response = {
        **VALID_RESPONSE,
        "normalized_schema": [
            {
                **VALID_RESPONSE["normalized_schema"][0],
                key: value,
            }
        ],
    }
    client = create_client(
        FakeModels(text=json.dumps(invalid_response))
    )

    with pytest.raises(LLMError, match="response schema"):
        asyncio.run(client.propose("test prompt"))


def test_propose_raises_on_invalid_json() -> None:
    client = create_client(FakeModels(text="not json"))

    with pytest.raises(LLMError, match="response schema"):
        asyncio.run(client.propose("test prompt"))