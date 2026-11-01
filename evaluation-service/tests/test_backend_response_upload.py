from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import REAL_RESPONSE_FILE, upload_backend_response

client = TestClient(app)


def test_upload_returns_summary():
    r = client.post("/backend-responses", files={"file": ("r.json", REAL_RESPONSE_FILE.read_bytes(), "application/json")})
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"response_id", "expires_at", "model", "mapping_count", "sources", "has_proposed_schema"}
    assert body["model"] == "gemini-3.8-flash" and body["mapping_count"] == 7
    assert body["sources"][2] == "Role" and body["has_proposed_schema"] is True


def test_get_and_delete():
    rid = upload_backend_response(client, REAL_RESPONSE_FILE.read_bytes())
    assert client.get(f"/backend-responses/{rid}").json()["response_id"] == rid
    assert client.delete(f"/backend-responses/{rid}").status_code == 204
    assert client.get(f"/backend-responses/{rid}").status_code == 404


def test_unknown_id_returns_404():
    assert client.get("/backend-responses/nope").status_code == 404
    assert client.delete("/backend-responses/nope").status_code == 404


def test_invalid_file_returns_422_with_reason():
    r = client.post("/backend-responses", files={"file": ("r.json", b'{"status": false}', "application/json")})
    assert r.status_code == 422 and "data" in r.json()["detail"]


def test_missing_file_returns_422():
    assert client.post("/backend-responses").status_code == 422