import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run(filename):
    backend = json.loads((FIXTURES / filename).read_text(encoding="utf-8"))
    r = client.post("/evaluate", json=backend)
    assert r.status_code == 200
    return r.json()["mapping_metrics"]


def test_perfect_response():
    m = run("backend_response_perfect.json")
    assert m == {
        "mapping_accuracy": 1.0,
        "coverage": 1.0,
        "high_confidence_accuracy": 1.0,
        "human_review_rate": 0.0,
    }


def test_flawed_response():
    m = run("backend_response_flawed.json")
    assert m["mapping_accuracy"] == pytest.approx(6 / 7)
    assert m["coverage"] == pytest.approx(1.0)
    assert m["high_confidence_accuracy"] == pytest.approx(5 / 6)
    assert m["human_review_rate"] == pytest.approx(1 / 7)