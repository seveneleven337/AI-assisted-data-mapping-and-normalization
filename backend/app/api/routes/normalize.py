"""
API route that returns the normalized data as a CSV download.

It takes the same CSV again together with the mappings from /analyze, which
the user may have reviewed. Gemini is not called again: the mappings are
applied directly, so the file always matches what the user saw.
"""


import re
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from app.api.pipeline import read_table
from app.postprocessing.export import export_csv


router = APIRouter()


class MappingInput(BaseModel):
    # Other fields, such as confidence and reason, are ignored, so the
    # mappings from /analyze can be sent back as they are.
    source: str = Field(min_length=1)
    target: str = Field(min_length=1)


_MAPPINGS_ADAPTER = TypeAdapter(list[MappingInput])


@router.post("/normalize")
async def normalize(
    file: UploadFile = File(...),
    mappings: str = Form(...),
) -> Response:
    table = await read_table(file)

    try:
        parsed_mappings = _MAPPINGS_ADAPTER.validate_json(mappings)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "Mappings must be a JSON list of objects with source and "
                "target, like the mappings returned by /analyze."
            ),
        ) from exc

    content = export_csv(
        table,
        {
            mapping.source: mapping.target
            for mapping in parsed_mappings
        },
    )

    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_output_filename(file.filename)}"'
            ),
        },
    )


def _output_filename(filename: str | None) -> str:
    stem = Path(filename or "data").stem

    # Only plain characters, so the name is safe inside the header.
    safe_stem = re.sub(r"[^A-Za-z0-9_.-]", "_", stem) or "data"

    return f"{safe_stem}_normalized.csv"
