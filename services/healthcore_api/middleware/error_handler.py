"""Standardized application error responses."""

from collections.abc import Mapping
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    """Register application and validation errors using a consistent JSON envelope."""

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        _: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        message = str(exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR",
                    "message": message,
                    "details": {},
                }
            },
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        first_error: Mapping[str, object] = exc.errors()[0] if exc.errors() else {}
        location = list(first_error.get("loc", ()))
        if location and location[0] in {"body", "query", "path"}:
            location = location[1:]
        field = ".".join(str(part) for part in location)
        message = str(first_error.get("msg", "Request validation failed"))
        is_incident_request = request.url.path.startswith("/api/incidents")
        return JSONResponse(
            status_code=400 if is_incident_request else 422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": message,
                    "details": {"field": field},
                }
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # Do not log the exception text or traceback: either can contain secrets,
        # request data, patient information, or filesystem paths.
        logger.error(
            "Unhandled API exception (method=%s, exception_type=%s)",
            request.method,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred.",
                    "details": {},
                }
            },
        )