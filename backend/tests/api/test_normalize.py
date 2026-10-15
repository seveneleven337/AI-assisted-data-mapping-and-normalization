from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.routes.normalize import get_gemini_client
from app.core.config import settings
from app.genai.llm.gemini import LLMError, LLMRateLimitError
from app.genai.response.models import NormalizationProposal
from app.main import app


client = TestClient(app)


PROPOSAL = NormalizationProposal.model_validate(
    {
        "normalized_schema": [
            {
                "name": "email",
                "dtype": "string",
                "description": "Email address of the employee.",
            }
        ],
        "mappings": [
            {
                "source_column": "email",
                "target_field": "email",
                "confidence": 0.95,
                "reason": "Values match the email pattern.",
            }
        ],
    }
)


class FakeGeminiClient:
    model = "fake-model"

    def __init__(self, error: LLMError | None = None) -> None:
        self.error = error
        self.prompts: list[str] = []

    async def propose(self, prompt: str) -> NormalizationProposal:
        self.prompts.append(prompt)

        if self.error is not None:
            raise self.error

        return PROPOSAL


@pytest.fixture
def fake_gemini() -> Iterator[FakeGeminiClient]:
    fake = FakeGeminiClient()
    app.dependency_overrides[get_gemini_client] = lambda: fake

    yield fake

    app.dependency_overrides.clear()


def post_csv(
    csv_content: str,
    filename: str = "employees.csv",
    domain: str | None = None,
):
    return client.post(
        "/normalize",
        files={
            "file": (
                filename,
                csv_content,
                "text/csv",
            )
        },
        data={"domain": domain} if domain else None,
    )


def test_normalize_returns_proposal(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv(
        "name,email\n"
        "Alice,alice@example.com\n",
        domain="hr",
    )

    assert response.status_code == 200
    assert response.json() == {
        "model": "fake-model",
        "proposal": PROPOSAL.model_dump(),
    }


def test_normalize_sends_built_prompt_to_gemini(
    fake_gemini: FakeGeminiClient,
) -> None:
    post_csv(
        "name,email\n"
        "Alice,alice@example.com\n",
        domain="hr",
    )

    prompt = fake_gemini.prompts[0]

    assert "You are an AI data normalization assistant." in prompt
    assert "alice@example.com" in prompt
    assert '"domain": "hr"' in prompt


def test_normalize_returns_bad_gateway_on_llm_error(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMError("Gemini returned an empty response.")

    response = post_csv("name\nAlice\n")

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Gemini returned an empty response."
    }


def test_normalize_returns_too_many_requests_on_rate_limit(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMRateLimitError(
        "Gemini rate limit reached. Try again later."
    )

    response = post_csv("name\nAlice\n")

    assert response.status_code == 429
    assert response.json() == {
        "detail": "Gemini rate limit reached. Try again later."
    }


def test_normalize_rejects_non_csv_file(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv("not a csv", filename="employees.xlsx")

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Only CSV files are supported."
    }
    assert fake_gemini.prompts == []


def test_normalize_requires_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    response = post_csv("name\nAlice\n")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Gemini is not configured. Set GEMINI_API_KEY."
    }