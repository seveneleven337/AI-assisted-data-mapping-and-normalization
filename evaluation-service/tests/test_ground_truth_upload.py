from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ground_truth_store import store

client = TestClient(app)
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ground_truth_file_hr_001.csv"


@pytest.fixture(autouse=True)
def clean_store():
    store.clear()
    yield
    store.clear()


def upload(content: bytes):
    return client.post("/ground-truth", files={"file": ("gt.csv", content, "text/csv")})


def test_upload_returns_summary():
    r = upload(FIXTURE.read_bytes())
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"ground_truth_id", "expires_at", "columns", "sources",
                         "categories", "value_rows", "has_values", "formats"}
    assert body["value_rows"] == 100 and body["has_values"] is True
    assert body["categories"] == {"easy": 4, "synonym": 3}
    assert body["sources"][2] == "Role" and body["columns"][2] == "job_title"


def test_get_returns_the_same_summary_without_values():
    created = upload(FIXTURE.read_bytes()).json()
    r = client.get(f"/ground-truth/{created['ground_truth_id']}")
    assert r.status_code == 200 and r.json() == created
    assert "rows" not in r.json()


def test_unknown_id_returns_404():
    assert client.get("/ground-truth/nope").status_code == 404
    assert client.delete("/ground-truth/nope").status_code == 404


def test_delete_removes_it():
    gt_id = upload(FIXTURE.read_bytes()).json()["ground_truth_id"]
    assert client.delete(f"/ground-truth/{gt_id}").status_code == 204
    assert client.get(f"/ground-truth/{gt_id}").status_code == 404


def test_mapping_only_upload():
    r = upload(b"source,A\naccepted_names,a\ncategory,easy\n")
    assert r.status_code == 201 and r.json()["has_values"] is False


def test_invalid_file_returns_422_with_reason():
    r = upload(b"wrong,header\n1,2\n")
    assert r.status_code == 422 and "row 1 must start with 'source'" in r.json()["detail"]


def test_missing_file_returns_422():
    assert client.post("/ground-truth").status_code == 422