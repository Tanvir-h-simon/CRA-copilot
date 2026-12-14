"""Our own error types.

Services raise these (they only say WHAT went wrong).
app/core/error_handlers.py turns them into HTTP responses (HOW it is shown).
"""


class AppError(Exception):
    """Base class: every custom error has an HTTP status code and a message."""

    status_code = 500
    default_detail = "Something went wrong"

    def __init__(self, detail: str | None = None):
        self.detail = detail or self.default_detail
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = 404
    default_detail = "Not found"


class ConflictError(AppError):
    status_code = 409
    default_detail = "Conflict"


class UnauthorizedError(AppError):
    status_code = 401
    default_detail = "Could not validate credentials"


class ForbiddenError(AppError):
    status_code = 403
    default_detail = "You don't have permission to do this"


class RateLimitError(AppError):
    status_code = 429
    default_detail = "Too many requests, please try again later"


class ServiceUnavailableError(AppError):
    status_code = 503
    default_detail = "Service unavailable"
