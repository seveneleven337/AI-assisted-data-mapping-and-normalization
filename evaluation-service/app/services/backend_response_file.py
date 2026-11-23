import json

from pydantic import ValidationError

from app.models.evaluation import BackendResponse
from app.services.xlsx_metadata import extract_embedded_json

MAX_BYTES = 10 * 1024 * 1024          # plain JSON
MAX_XLSX_BYTES = 25 * 1024 * 1024     # .xlsx upload


def _describe(err: dict) -> str:
    where = ".".join(str(p) for p in err["loc"]) or "file"
    return f"{where}: {err['msg']}"       # never include err["input"]


def parse_backend_response(content: bytes) -> BackendResponse:
    """Parse a downloaded backend response (.json or .xlsx with embedded JSON)."""
    if content[:2] == b"PK":                          # ZIP signature: an .xlsx
        if len(content) > MAX_XLSX_BYTES:
            raise ValueError("file is larger than 25 MB")
        content = extract_embedded_json(content)
    elif len(content) > MAX_BYTES:
        raise ValueError("file is larger than 10 MB")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("file is not UTF-8")
    if not text.strip():
        raise ValueError("file is empty")

    try:
        raw = json.loads(text)
    except json.JSONDecodeError:
        raw = None
    if isinstance(raw, dict) and "mapping_metrics" in raw and "data" not in raw:
        raise ValueError(
            "this looks like an evaluation result, not a backend response. "
            "Upload the normalization response downloaded from the backend."
        )
    try:
        return BackendResponse.model_validate_json(text)
    except ValidationError as e:
        problems = "; ".join(_describe(err) for err in e.errors()[:5])
        raise ValueError(f"not a valid backend response: {problems}")