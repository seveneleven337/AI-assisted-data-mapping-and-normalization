# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

import json

import pytest

from app.services.backend_response_file import MAX_BYTES, parse_backend_response
from tests.helpers import REAL_RESPONSE_FILE

GOOD = {"data": {"model": "m", "mappings": [{"source": "A", "target": "a", "confidence": 0.9}]}}


def parse(obj) -> object:
    return parse_backend_response(json.dumps(obj).encode("utf-8"))


def test_real_file_parses():
    r = parse_backend_response(REAL_RESPONSE_FILE.read_bytes())
    assert r.data.model == "gemini-3.8-flash"
    assert len(r.data.mappings) == 7
    # assert r.data.proposed_schema is not None


# def test_proposed_schema_is_optional():
#     assert parse(GOOD).data.proposed_schema is None

def test_proposed_schema_in_the_file_is_ignored():
    # The backend may still send it. It parses, and the service doesn't use it.
    with_schema = {"data": {"model": "m", "mappings": [], "proposed_schema": {"fields": []}}}
    assert parse(with_schema).data.model == "m"
    assert not hasattr(parse(with_schema).data, "proposed_schema")


def test_bom_is_tolerated():
    assert parse_backend_response(b"\xef\xbb\xbf" + json.dumps(GOOD).encode()).data.model == "m"


@pytest.mark.parametrize("content,message", [
    (b"", "empty"),
    (b"   \n", "empty"),
    (b"not json", "not a valid backend response"),
    (b"\xff\xfe\x00", "not UTF-8"),
    (b'{"status": false, "code": 500, "message": "boom"}', "data"),
    (b'{"data": {"model": "m"}}', "data.mappings"),
])
def test_bad_files_are_rejected(content, message):
    with pytest.raises(ValueError, match=message):
        parse_backend_response(content)


def test_error_names_the_field_and_does_not_echo_values():
    bad = {"data": {"model": "m", "mappings": [{"source": "SECRET_SOURCE", "target": "t", "confidence": 1.5}]}}
    with pytest.raises(ValueError) as e:
        parse(bad)
    assert "data.mappings.0.confidence" in str(e.value)
    assert "SECRET_SOURCE" not in str(e.value)


def test_oversized_file_is_rejected():
    with pytest.raises(ValueError, match="larger than"):
        parse_backend_response(b"x" * (MAX_BYTES + 1))