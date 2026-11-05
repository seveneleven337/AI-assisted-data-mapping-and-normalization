import pytest

from app.models.evaluation import BackendData
from app.services.processing import build_processing

MAPPING = {"source": "A", "target": "a", "confidence": 0.9}


def data(mappings=4, **extra):
    return BackendData.model_validate({"model": "m", "mappings": [MAPPING] * mappings, **extra})


FULL = {
    "time": {"preprocessing_ms": 100, "gemini_ms": 800, "postprocessing_ms": 100},
    "tokens": {"prompt": 200, "response": 100, "thinking": 100, "total": 400},
    "summary": {"rows": 50},
}


def test_full_calculation():
    p = build_processing(data(**FULL))
    assert p.total_ms == 1000
    assert p.ai_share == pytest.approx(0.8)
    assert p.per_mapping_ms == 250
    assert p.ai_per_mapping_ms == 200
    assert p.per_row_ms == 20
    assert p.tokens.per_mapping == 100
    assert (p.mapping_count, p.rows) == (4, 50)


def test_no_time_and_no_tokens_gives_none():
    assert build_processing(data()) is None


def test_missing_stage_means_no_total():
    p = build_processing(data(time={"gemini_ms": 800}))
    assert p.total_ms is None and p.per_mapping_ms is None and p.ai_share is None
    assert p.ai_per_mapping_ms == 200            # AI-only average still works


def test_zero_mappings_does_not_divide():
    p = build_processing(data(mappings=0, **FULL))
    assert p.total_ms == 1000
    assert p.per_mapping_ms is None and p.ai_per_mapping_ms is None and p.tokens.per_mapping is None


def test_missing_rows_gives_no_per_row():
    p = build_processing(data(time=FULL["time"]))
    assert p.rows is None and p.per_row_ms is None and p.total_ms == 1000


def test_tokens_only():
    p = build_processing(data(tokens=FULL["tokens"]))
    assert p.total_ms is None and p.tokens.total == 400


def test_zero_total_does_not_divide():
    p = build_processing(data(time={"preprocessing_ms": 0, "gemini_ms": 0, "postprocessing_ms": 0}))
    assert p.total_ms == 0
    assert p.ai_share is None                      # 0 / 0 is undefined
    assert p.per_mapping_ms == 0                   # 0 / 4 mappings is a real zero
    assert p.per_row_ms is None                    # no row count was sent