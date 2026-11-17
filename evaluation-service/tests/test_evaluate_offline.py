import json

from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import (
    REAL_RESPONSE_FILE, post_evaluate, upload_backend_response, upload_ground_truth, make_xlsx
)

client = TestClient(app)
REAL = json.loads(REAL_RESPONSE_FILE.read_text(encoding="utf-8"))


def offline(gt_id, response_id):
    return client.post("/evaluate-offline", params={"ground_truth_id": gt_id, "response_id": response_id})


def without_timing(body: dict) -> dict:
    return {k: v for k, v in body.items() if k != "timing"}


def test_offline_matches_online_exactly():
    # The whole point: same inputs, same scores, no matter which path ran
    online = post_evaluate(client, REAL).json()
    gt_id = upload_ground_truth(client)
    rid = upload_backend_response(client, REAL)
    result = offline(gt_id, rid)
    assert result.status_code == 200
    assert without_timing(result.json()) == without_timing(online)


def test_offline_response_has_the_full_contract():
    body = offline(upload_ground_truth(client), upload_backend_response(client, REAL)).json()
    assert set(body) == {"model", "domain_knowledge_used", "mapping_metrics", "category_accuracy",
                         "mapping_results", "unmapped_sources", "value_metrics", "warnings", "success_criteria", "value_success_criteria", "processing", "timing"}


def test_uploads_are_reusable():
    gt_id = upload_ground_truth(client)
    rid = upload_backend_response(client, REAL)
    first, second = offline(gt_id, rid), offline(gt_id, rid)
    assert first.status_code == second.status_code == 200
    assert without_timing(first.json()) == without_timing(second.json())


def test_one_response_scored_against_two_ground_truths():
    rid = upload_backend_response(client, {"data": {"model": "m", "mappings": [
        {"source": "Role", "target": "occupation", "confidence": 0.98}]}})
    base = "source,Role\naccepted_names,{}\ncategory,synonym\n"

    def accuracy(names):
        gt_id = upload_ground_truth(client, base.format(names).encode())
        return offline(gt_id, rid).json()["mapping_metrics"]["mapping_accuracy"]

    assert accuracy("job_title") == 0.0
    assert accuracy("job_title|occupation") == 1.0


def test_unknown_ground_truth_returns_404():
    rid = upload_backend_response(client, REAL)
    r = offline("nope", rid)
    assert r.status_code == 404 and "Ground truth" in r.json()["detail"]


def test_unknown_response_returns_404():
    r = offline(upload_ground_truth(client), "nope")
    assert r.status_code == 404 and "Backend response" in r.json()["detail"]


def test_missing_ids_return_422():
    assert client.post("/evaluate-offline").status_code == 422
    assert client.post("/evaluate-offline", params={"ground_truth_id": "x"}).status_code == 422


def test_offline_warns_on_mismatched_files():
    gt_id = upload_ground_truth(client, b"source,Other\naccepted_names,x\ncategory,easy\n")
    rid = upload_backend_response(client, REAL)
    body = offline(gt_id, rid).json()
    assert [w["code"] for w in body["warnings"]] == ["no_matching_sources"]


def test_xlsx_upload_matches_plain_json_offline():
    gt_id = upload_ground_truth(client)
    plain = offline(gt_id, upload_backend_response(client, REAL))
    xlsx = offline(gt_id, upload_backend_response(client, make_xlsx(REAL)))
    assert xlsx.status_code == 200
    assert without_timing(xlsx.json()) == without_timing(plain.json())