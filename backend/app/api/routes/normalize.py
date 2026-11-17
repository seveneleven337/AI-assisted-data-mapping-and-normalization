
"""
API route that downloads a previously normalized table as an Excel workbook
(.xlsx).

The table is retrieved using the download_id returned by /analyze.
This endpoint does not accept a request body.

The file also holds the /analyze response that created the download, in its
metadata (see app/postprocessing/export.py).
"""

import json
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.response import APIResponse
from app.core.download_store import get_normalized_data
from app.postprocessing.export import export_xlsx

router = APIRouter()

XLSX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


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

    content = export_xlsx(
        stored_data.columns,
        stored_data.rows,
        analysis=_analysis(stored_data.analysis, download_id),
    )

    return Response(
        content=content,
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_output_filename(stored_data.filename)}"'
            ),
        },
    )


def _analysis(
    stored: str | None,
    download_id: str,
) -> dict[str, Any] | None:
    if stored is None:
        return None

    # /analyze saved its response before the download_id existed. With it
    # added, the metadata is the same as the response /analyze returned.
    analysis = json.loads(stored)
    analysis["data"]["download_id"] = download_id

    return analysis


def _output_filename(filename: str | None) -> str:
    stem = Path(filename or "data").stem

    # Restrict the filename to safe characters for the response header.
    safe_stem = re.sub(r"[^A-Za-z0-9_.-]", "_", stem) or "data"

    return f"{safe_stem}_normalized.xlsx"
