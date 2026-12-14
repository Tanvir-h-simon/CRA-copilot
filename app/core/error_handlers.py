"""Global error handlers: one place that turns errors into clean JSON responses.

No stack traces or raw database errors ever reach the client.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AppError, UnauthorizedError

logger = logging.getLogger(__name__)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    headers = None
    if isinstance(exc, UnauthorizedError):
        # HTTP standard: a 401 for token auth tells the client which scheme to use
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)


async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    # e.g. a duplicate value in a unique column. Never send str(exc): it contains raw SQL.
    return JSONResponse(
        status_code=409,
        content={"detail": "Conflict: this data already exists or breaks a rule"},
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log the real error for us, show a neutral message to the client
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
