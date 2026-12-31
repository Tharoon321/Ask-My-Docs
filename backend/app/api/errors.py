"""Turn exceptions into safe HTTP responses.

Full details go to the server log; the user only sees a short message.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from google.genai.errors import APIError

from app.services.accounts import LoginError, SignupError
from app.services.documents import DocumentError
from app.services.limits import RateLimitError

logger = logging.getLogger(__name__)


def handle_invalid_request(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    # FastAPI's default reply repeats the input, which could be a password.
    first = error.errors()[0]
    field = first["loc"][-1]
    return JSONResponse({"detail": f"Check the {field}: {first['msg']}."}, 422)


def handle_user_mistake(request: Request, error: ValueError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, 422)


def handle_login_error(request: Request, error: LoginError) -> JSONResponse:
    return JSONResponse({"detail": "Wrong username or password."}, 401)


def handle_rate_limit(request: Request, error: RateLimitError) -> JSONResponse:
    minutes = -(-error.retry_after // 60)  # rounded up
    wait = f"{minutes} min" if minutes < 60 else f"{-(-minutes // 60)} h"
    return JSONResponse(
        {"detail": f"You've reached the limit. Try again in {wait}."},
        429,
        headers={"Retry-After": str(error.retry_after)},
    )


def handle_gemini_error(request: Request, error: APIError) -> JSONResponse:
    logger.error("Gemini call failed", exc_info=error)
    return JSONResponse(
        {"detail": "The AI service is busy. Try again in a minute."}, 503
    )


def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error("Request to %s failed", request.url.path, exc_info=error)
    return JSONResponse({"detail": "Something went wrong. Please try again."}, 500)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, handle_invalid_request)
    app.add_exception_handler(SignupError, handle_user_mistake)
    app.add_exception_handler(DocumentError, handle_user_mistake)
    app.add_exception_handler(LoginError, handle_login_error)
    app.add_exception_handler(RateLimitError, handle_rate_limit)
    app.add_exception_handler(APIError, handle_gemini_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
