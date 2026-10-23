"""
A standard envelope for API responses, ported from the JavaScript `response`
class used by the team:

    {"status": bool, "code": int, "message": str, "data": any}

`status` is true on success, `code` matches the HTTP status code, and `data`
holds the payload (null on errors).

Routes return `APIResponse.success(...)`, and
`APIResponse.error(...).to_json_response()` for errors, so the HTTP status
matches `code`. Helpers and dependencies cannot return a response, so they
raise `HTTPException`; the handlers registered below turn those, and
FastAPI's own errors, into the same envelope, so every endpoint answers in
one shape.
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class APIResponse(BaseModel):
    # Same fields and defaults as the JavaScript class.
    status: bool = False
    code: int = 400
    message: str = ""
    data: Any = None

    @classmethod
    def success(
        cls,
        data: Any = None,
        message: str = "",
    ) -> "APIResponse":
        return cls(
            status=True,
            code=200,
            message=message,
            data=data,
        )

    @classmethod
    def error(
        cls,
        code: int = 400,
        message: str = "",
        data: Any = None,
    ) -> "APIResponse":
        return cls(
            status=False,
            code=code,
            message=message,
            data=data,
        )

    def to_json_response(
        self,
        headers: dict[str, str] | None = None,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=self.code,
            content=self.model_dump(mode="json"),
            headers=headers,
        )


async def _http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    return APIResponse.error(
        code=exc.status_code,
        message=str(exc.detail),
    ).to_json_response(headers=exc.headers)


async def _validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return APIResponse.error(
        code=422,
        message="Invalid request.",
        data=jsonable_encoder(exc.errors()),
    ).to_json_response()


async def _unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    # Details stay in the server log; the client gets a generic message.
    return APIResponse.error(
        code=500,
        message="Something went wrong on the server. Try again later.",
    ).to_json_response()


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        StarletteHTTPException,
        _http_exception_handler,
    )
    app.add_exception_handler(
        RequestValidationError,
        _validation_exception_handler,
    )
    app.add_exception_handler(
        Exception,
        _unexpected_exception_handler,
    )
