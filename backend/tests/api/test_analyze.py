import re
from collections.abc import Iterator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.api.routes import analyze as analyze_route
from app.api.routes.analyze import get_gemini_client
from app.core.config import settings
from app.genai.llm.gemini import (
    LLMError,
    LLMRateLimitError,
    ProposalResult,
    TokenUsage,
)
from app.genai.response.models import NormalizationProposal
from app.main import app
from app.postprocessing.export import read_analysis


client = TestClient(app)


PROPOSAL = NormalizationProposal.model_validate(
    {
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
                "source_column": "email",
                "target_field": "email",
                "confidence": 0.95,
                "reason": "Values match the email pattern.",
            }
        ],
    }
)


TOKENS = TokenUsage(prompt=120, response=45, thinking=300, total=465)


class FakeGeminiClient:
    model = "fake-model"

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.tokens: TokenUsage | None = TOKENS
        self.prompts: list[str] = []

    async def propose(self, prompt: str) -> ProposalResult:
        self.prompts.append(prompt)

        if self.error is not None:
            raise self.error

        return ProposalResult(proposal=PROPOSAL, tokens=self.tokens)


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
    context: str | None = None,
):
    data = {
        key: value
        for key, value in {"domain": domain, "context": context}.items()
        if value is not None
    }

    return client.post(
        "/analyze",
        files={
            "file": (
                filename,
                csv_content,
                "text/csv",
            )
        },
        data=data or None,
    )


def use_fake_clock(
    monkeypatch: pytest.MonkeyPatch,
    *seconds: float,
) -> None:
    clock = iter(seconds)
    monkeypatch.setattr(analyze_route, "perf_counter", lambda: next(clock))


def error_body(code: int, message: str) -> dict[str, object]:
    return {
        "status": False,
        "code": code,
        "message": message,
        "data": None,
    }


def test_analyze_returns_report(
    fake_gemini: FakeGeminiClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Start, prompt sent, answer received, report built.
    use_fake_clock(monkeypatch, 1.0, 1.05, 2.25, 2.27)

    response = post_csv(
        "name,email\n"
        "Alice,Alice@Example.COM\n",
        domain="hr",
    )

    body = response.json()

    # A new random ID on every call, so it is checked on its own.
    download_id = body["data"].pop("download_id")

    assert response.status_code == 200
    assert re.fullmatch(r"[0-9a-f]{32}", download_id)
    assert body == {
        "status": True,
        "code": 200,
        "message": "Normalization proposal created.",
        "data": {
            "mappings": [
                {
                    "source": "email",
                    "target": "email",
                    "dtype": "string",
                    "confidence": 0.95,
                    "status": "high_confidence",
                    "description": "Email address of the employee.",
                    "reason": "Values match the email pattern.",
                }
            ],
            "summary": {
                "rows": 1,
                "rows_changed": 1,
                "rows_with_unconverted_values": 0,
                "columns_in_file": 2,
                "columns_mapped_by_gemini": 1,
                "columns_not_mapped": 1,
                "fields_proposed_by_gemini": 1,
                "mappings_high_confidence": 1,
                "mappings_to_review": 0,
                "review_threshold": 0.95,
                "warnings": 1,
            },
            "warnings": [
                "'name' has no mapping and keeps its original name.",
            ],
            # The email is lower-cased as proposed; the unmapped name is
            # copied unchanged.
            "normalized": {
                "columns": ["name", "email"],
                "rows": [
                    {"name": "Alice", "email": "alice@example.com"},
                ],
            },
            "model": "fake-model",
            "time": {
                "preprocessing_ms": 50,
                "gemini_ms": 1200,
                "postprocessing_ms": 20,
            },
            "tokens": {
                "prompt": 120,
                "response": 45,
                "thinking": 300,
                "total": 465,
            },
            "domain": {"sent": True, "name": "hr", "has_knowledge": True},
        },
    }


def test_analyze_shows_mappings_first_and_download_id_last(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv("email\nalice@example.com\n")

    assert list(response.json()["data"]) == [
        "mappings",
        "summary",
        "warnings",
        "normalized",
        "model",
        "time",
        "tokens",
        "domain",
        "download_id",
    ]


def test_analyze_shows_null_tokens_when_gemini_does_not_report_them(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.tokens = None

    response = post_csv("email\nalice@example.com\n")

    assert response.json()["data"]["tokens"] is None


def test_analyze_download_id_downloads_normalized_table(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv(
        "name,email\n"
        "Alice,Alice@Example.COM\n",
    )

    download_id = response.json()["data"]["download_id"]
    download = client.get(f"/normalize/{download_id}")

    assert download.status_code == 200
    assert download.headers["content-disposition"] == (
        'attachment; filename="employees_normalized.xlsx"'
    )

    worksheet = load_workbook(BytesIO(download.content)).active

    assert list(worksheet.iter_rows(values_only=True)) == [
        ("name", "email"),
        ("Alice", "alice@example.com"),
    ]


def test_analyze_response_is_stored_in_the_download_metadata(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv(
        "name,email\n"
        "Alice,Alice@Example.COM\n",
    )

    download = client.get(
        f"/normalize/{response.json()['data']['download_id']}"
    )

    assert read_analysis(download.content) == response.json()


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        (None, {"sent": False, "name": None, "has_knowledge": False}),
        ("   ", {"sent": False, "name": None, "has_knowledge": False}),
        (" HR ", {"sent": True, "name": "hr", "has_knowledge": True}),
        ("Finance", {"sent": True, "name": "finance", "has_knowledge": False}),
    ],
)
def test_analyze_shows_the_domain_in_the_response_and_metadata(
    fake_gemini: FakeGeminiClient,
    domain: str | None,
    expected: dict[str, object],
) -> None:
    response = post_csv("email\nalice@example.com\n", domain=domain)
    data = response.json()["data"]

    assert data["domain"] == expected

    download = client.get(f"/normalize/{data['download_id']}")

    assert read_analysis(download.content)["data"]["domain"] == expected


def test_analyze_measures_real_time_in_whole_ms(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv("email\nalice@example.com\n")

    time = response.json()["data"]["time"]

    assert list(time) == [
        "preprocessing_ms",
        "gemini_ms",
        "postprocessing_ms",
    ]
    assert all(
        isinstance(value, int) and value >= 0
        for value in time.values()
    )


def test_analyze_calls_gemini_once(
    fake_gemini: FakeGeminiClient,
) -> None:
    post_csv("email\nalice@example.com\n")

    assert len(fake_gemini.prompts) == 1


def test_analyze_prints_report_to_terminal(
    fake_gemini: FakeGeminiClient,
    capsys: pytest.CaptureFixture[str],
) -> None:
    post_csv(
        "email\n"
        "alice@example.com\n",
    )

    output = capsys.readouterr().out

    assert "=== Normalization result (fake-model) ===" in output
    assert "alice@example.com" in output


def test_analyze_sends_built_prompt_to_gemini(
    fake_gemini: FakeGeminiClient,
) -> None:
    post_csv(
        "name,email\n"
        "Alice,alice@example.com\n",
        domain="hr",
        context="email is the work email address",
    )

    prompt = fake_gemini.prompts[0]

    assert "You are an AI data normalization assistant." in prompt
    assert "alice@example.com" in prompt
    assert '"domain": "hr"' in prompt
    assert '"user_context": "email is the work email address"' in prompt


def test_analyze_rejects_too_long_context(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv(
        "name\nAlice\n",
        context="x" * (settings.MAX_CONTEXT_LENGTH + 1),
    )

    body = response.json()

    assert response.status_code == 422
    assert body["message"] == "Invalid request."
    assert body["data"][0]["loc"] == ["body", "context"]
    assert fake_gemini.prompts == []


def test_analyze_rejects_too_large_file(
    fake_gemini: FakeGeminiClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)

    response = post_csv("name\n" + "x" * (1024 * 1024))

    assert response.status_code == 413
    assert response.json() == error_body(
        413,
        "File is too large. The maximum size is 1 MB. Upload a smaller file.",
    )
    assert fake_gemini.prompts == []


def test_analyze_returns_bad_gateway_on_llm_error(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMError("Gemini returned an empty response.")

    response = post_csv("name\nAlice\n")

    assert response.status_code == 502
    assert response.json() == error_body(
        502,
        "Gemini returned an empty response.",
    )


def test_analyze_shows_gemini_message_when_overloaded(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMError(
        "This model is currently experiencing high demand. Spikes in "
        "demand are usually temporary. Please try again later.",
        code=503,
    )

    response = post_csv("name\nAlice\n")

    assert response.status_code == 503
    assert response.json() == error_body(
        503,
        "This model is currently experiencing high demand. Spikes in "
        "demand are usually temporary. Please try again later.",
    )


def test_analyze_reports_other_gemini_errors_as_bad_gateway(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMError(
        "Request contains an invalid argument.",
        code=400,
    )

    response = post_csv("name\nAlice\n")

    assert response.status_code == 502
    assert response.json() == error_body(
        502,
        "Request contains an invalid argument.",
    )


def test_analyze_returns_too_many_requests_on_rate_limit(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = LLMRateLimitError(
        "Resource has been exhausted.",
        code=429,
    )

    response = post_csv("name\nAlice\n")

    assert response.status_code == 429
    assert response.json() == error_body(
        429,
        "Resource has been exhausted.",
    )


def test_analyze_rejects_non_csv_file(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = post_csv("not a csv", filename="employees.xlsx")

    assert response.status_code == 400
    assert response.json() == error_body(
        400,
        "Only CSV files are supported. Choose a file that ends in .csv.",
    )
    assert fake_gemini.prompts == []


def test_analyze_requires_file(
    fake_gemini: FakeGeminiClient,
) -> None:
    response = client.post("/analyze")

    body = response.json()

    assert response.status_code == 422
    assert body["status"] is False
    assert body["code"] == 422
    assert body["message"] == "Invalid request."
    assert body["data"][0]["loc"] == ["body", "file"]


def test_analyze_wraps_unexpected_errors(
    fake_gemini: FakeGeminiClient,
) -> None:
    fake_gemini.error = RuntimeError("boom")

    response = TestClient(
        app,
        raise_server_exceptions=False,
    ).post(
        "/analyze",
        files={"file": ("employees.csv", "name\nAlice\n", "text/csv")},
    )

    assert response.status_code == 500
    assert response.json() == error_body(
        500,
        "Something went wrong on the server. Try again later.",
    )


def test_analyze_requires_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    response = post_csv("name\nAlice\n")

    assert response.status_code == 503
    assert response.json() == error_body(
        503,
        "Gemini is not configured. Set GEMINI_API_KEY.",
    )
