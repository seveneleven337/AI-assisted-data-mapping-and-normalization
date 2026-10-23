
"""
API route that downloads a previously normalized table as CSV.

The table is retrieved using the download_id returned by /analyze.
This endpoint does not accept a request body.
"""

import re
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.response import APIResponse
from app.core.download_store import get_normalized_data
from app.postprocessing.export import export_csv

router = APIRouter()


@router.get("/normalize/{download_id}")
def normalize(download_id: str) -> Response:
    stored_data = get_normalized_data(download_id)

    if stored_data is None:
        return APIResponse.error(
            code=404,
            message=(
                "The download was not found or has expired. "
                "Run /analyze again to generate a new download."
            ),
        ).to_json_response()

    if len(set(stored_data.columns)) != len(stored_data.columns):
        return APIResponse.error(
            code=500,
            message="The stored normalized table contains duplicate columns.",
        ).to_json_response()

    content = export_csv(
        stored_data.columns,
        stored_data.rows,
    )

    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_output_filename(stored_data.filename)}"'
            ),
        },
    )


def _output_filename(filename: str | None) -> str:
    stem = Path(filename or "data").stem

    # Restrict the filename to safe characters for the response header.
    safe_stem = re.sub(r"[^A-Za-z0-9_.-]", "_", stem) or "data"

    return f"{safe_stem}_normalized.csv"
