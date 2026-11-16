import io
import json
import zipfile

import pytest

from app.services.backend_response_file import parse_backend_response
from app.services.xlsx_metadata import MAX_JSON_BYTES, extract_embedded_json
from tests.helpers import REAL_RESPONSE_FILE, make_xlsx

GOOD = {"data": {"model": "m", "mappings": [{"source": "R&D", "target": "a", "confidence": 0.9}]}}


def test_xlsx_parses_like_plain_json():
    plain = parse_backend_response(json.dumps(GOOD).encode())
    assert parse_backend_response(make_xlsx(GOOD)) == plain


def test_escaped_characters_survive_the_xml_round_trip():
    assert parse_backend_response(make_xlsx(GOOD)).data.mappings[0].source == "R&D"


def test_real_file_embedded():
    r = parse_backend_response(make_xlsx(REAL_RESPONSE_FILE.read_text(encoding="utf-8")))
    assert r.data.model == "gemini-3.8-flash" and len(r.data.mappings) == 7


def test_item_props_parts_are_ignored():
    x = make_xlsx(GOOD, part="customXml/item2.xml",
                  extra_parts={"customXml/itemProps2.xml": "<ds/>", "customXml/item1.xml": "<other>hello</other>"})
    assert parse_backend_response(x).data.model == "m"


def test_correct_namespace_is_preferred():
    other = '<x xmlns="urn:other">{"data": {"model": "wrong", "mappings": []}}</x>'
    x = make_xlsx(GOOD, part="customXml/item2.xml", extra_parts={"customXml/item1.xml": other})
    assert parse_backend_response(x).data.model == "m"


def test_other_namespace_is_used_as_a_fallback():
    assert parse_backend_response(make_xlsx(GOOD, namespace="urn:something:else")).data.model == "m"


def test_corrupt_zip():
    with pytest.raises(ValueError, match="not a valid .xlsx"):
        parse_backend_response(b"PK\x03\x04 garbage")


def test_missing_custom_xml_explains_why():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", "<w/>")
    with pytest.raises(ValueError, match="Upload the file as downloaded"):
        parse_backend_response(buf.getvalue())


def test_custom_xml_without_a_response():
    x = make_xlsx("not json at all")
    with pytest.raises(ValueError, match="none of it contains"):
        parse_backend_response(x)


def test_invalid_json_inside_the_xml():
    with pytest.raises(ValueError, match="not a valid backend response"):
        parse_backend_response(make_xlsx('{"data": '))


def test_evaluation_result_inside_xlsx_is_recognized():
    with pytest.raises(ValueError, match="evaluation result"):
        parse_backend_response(make_xlsx({"model": "m", "mapping_metrics": {}}))


def test_entity_expansion_is_rejected():
    bomb = '<!DOCTYPE a [<!ENTITY x "boom">]><a>&x;</a>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("customXml/item1.xml", bomb)
    with pytest.raises(ValueError, match="customXml data found"):
        extract_embedded_json(buf.getvalue())


def test_oversized_embedded_data_is_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("customXml/item1.xml", b"0" * (MAX_JSON_BYTES + 1))   # compresses to a few KB
    with pytest.raises(ValueError, match="larger than 10 MB"):
        extract_embedded_json(buf.getvalue())