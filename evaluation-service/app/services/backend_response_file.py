from pydantic import ValidationError

from app.models.evaluation import BackendResponse

MAX_BYTES = 10 * 1024 * 1024


def _describe(err: dict) -> str:
    where = ".".join(str(p) for p in err["loc"]) or "file"
    return f"{where}: {err['msg']}"       # never include err["input"]


def parse_backend_response(content: bytes) -> BackendResponse:
    """Parse a downloaded backend response. Raises ValueError with a readable message."""
    if len(content) > MAX_BYTES:
        raise ValueError("file is larger than 10 MB")
    try:
        text = content.decode("utf-8-sig")  # also strips a BOM
    except UnicodeDecodeError:
        raise ValueError("file is not UTF-8")
    if not text.strip():
        raise ValueError("file is empty")
    try:
        return BackendResponse.model_validate_json(text)
    except ValidationError as e:
        problems = "; ".join(_describe(err) for err in e.errors()[:5])
        raise ValueError(f"not a valid backend response: {problems}")