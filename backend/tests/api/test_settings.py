import pytest
from fastapi.testclient import TestClient

from app.api.routes.settings import CONFIDENCE_NOTE
from app.core.config import settings
from app.main import app


client = TestClient(app)


def test_settings_returns_ui_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)

    response = client.get("/settings")

    assert response.status_code == 200
    assert response.json() == {
        "status": True,
        "code": 200,
        "message": "Settings loaded.",
        "data": {
            "max_file_size_mb": 5,
            "max_file_size_bytes": 5 * 1024 * 1024,
            "max_context_length": 2000,
            "domains": ["hr"],
            "review_threshold": 0.95,
            "confidence_note": CONFIDENCE_NOTE,
        },
    }
