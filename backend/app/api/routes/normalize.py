"""
API route that returns the normalized data as a CSV download.

All normalization is done by /analyze. This route only writes the table it is
given as CSV: the frontend sends back `data.normalized` from /analyze, with
the original file name if it wants the download to be named after it.
"""


import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.postprocessing.export import export_csv


router = APIRouter()


class NormalizedData(BaseModel):
    columns: list[str] = Field(min_length=1)
    rows: list[dict[str, str | None]]
    # Name of the uploaded file, used to name the download.
    filename: str | None = None


@router.post("/normalize")
def normalize(data: NormalizedData) -> Response:
    if len(set(data.columns)) != len(data.columns):
        raise HTTPException(
            status_code=422,
            detail=(
                "Column names must be unique. Send the normalized table "
                "from /analyze as it is."
            ),
        )

    content = export_csv(data.columns, data.rows)

    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_output_filename(data.filename)}"'
            ),
        },
    )


def _output_filename(filename: str | None) -> str:
    stem = Path(filename or "data").stem

    # Only plain characters, so the name is safe inside the header.
    safe_stem = re.sub(r"[^A-Za-z0-9_.-]", "_", stem) or "data"

    return f"{safe_stem}_normalized.csv"
