# PARKED(schema): backend removed proposed_schema on purpose. Kept for possible future use.

import io
import json
import zipfile
from xml.sax.saxutils import escape
from app.models.evaluation import Mapping
# from app.models.evaluation import ProposedField, ProposedSchema
from app.services.ground_truth_store import store

# --- Fixture paths ---
from pathlib import Path

NS = "urn:data-normalization-engine:analysis"

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GT_FILE = FIXTURES / "ground_truth_file_hr_001.csv"
REAL_RESPONSE_FILE = FIXTURES / "backend_response_real_001.json"

# --- Pure-function test data (service tests) ---
CATEGORIES = {"emp_no": "easy", "mail_address": "easy", "monthly_pay": "synonym"}

TRUTH = {
    "emp_no": {"employee_id"},
    "mail_address": {"email"},
    "monthly_pay": {"salary"},
}


def m(source, target, conf=0.98):
    return Mapping(source=source, target=target, confidence=conf)


# def f(name, *sources):
#     return ProposedField(name=name, sources=list(sources))


# def schema(*fields):
#     return ProposedSchema(fields=list(fields))


# --- Endpoint helper ---
def upload_ground_truth(client, gt_bytes=None) -> str:
    """Upload a ground truth file (default: the HR fixture) and return its ID."""
    r = client.post("/ground-truth", files={
        "file": ("gt.csv", gt_bytes or GT_FILE.read_bytes(), "text/csv")})
    assert r.status_code == 201, r.text
    return r.json()["ground_truth_id"]


def post_evaluate(client, payload, gt_bytes=None):
    """Upload the ground truth, then POST the backend response to /evaluate with its ID."""
    store.clear()
    gt_id = upload_ground_truth(client, gt_bytes)
    return client.post("/evaluate", params={"ground_truth_id": gt_id}, json=payload)


def upload_backend_response(client, payload) -> str:
    """Upload a backend response (bytes or dict) and return its ID."""
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    r = client.post("/backend-responses", files={"file": ("response.json", body, "application/json")})
    assert r.status_code == 201, r.text
    return r.json()["response_id"]


def make_xlsx(payload, part="customXml/item1.xml", namespace=NS, extra_parts=None) -> bytes:
    """A minimal .xlsx-like ZIP with the JSON embedded as the text of a customXml part."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    xml = f'<analysis xmlns="{namespace}">{escape(text)}</analysis>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr(part, xml)
        for name, data in (extra_parts or {}).items():
            z.writestr(name, data)
    return buf.getvalue()