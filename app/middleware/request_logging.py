from __future__ import annotations

import logging
import re
import time
import uuid

from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import PlainTextResponse, Response

from app.logging_config import LOGGER, REQUEST_ID

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def request_id_from_header(value: str | None) -> str:
    if value is not None and REQUEST_ID_PATTERN.fullmatch(value):
        return value
    return str(uuid.uuid4())


async def log_http_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id = request_id_from_header(request.headers.get("X-Request-ID"))
    context_token = REQUEST_ID.set(request_id)
    started_at = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started_at) * 1000, 3)
        LOGGER.log(
            logging.ERROR,
            "HTTP request failed",
            extra={
                "event": "http_request_failed",
                "request_id": request_id,
                "method": request.method,
                "endpoint": "unhandled",
                "status_code": 500,
                "duration_ms": duration_ms,
                "exception_type": type(exc).__name__,
            },
        )
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers={"X-Request-ID": request_id},
        )
    else:
        response.headers["X-Request-ID"] = request_id
        duration_ms = round((time.perf_counter() - started_at) * 1000, 3)
        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unmatched")
        status_code = response.status_code
        level = logging.ERROR if status_code >= 500 else logging.WARNING if status_code >= 400 else logging.INFO
        LOGGER.log(
            level,
            "HTTP request completed",
            extra={
                "event": "http_request_completed",
                "request_id": request_id,
                "method": request.method,
                "endpoint": endpoint,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "outcome": "success" if status_code < 400 else "failure",
            },
        )
        return response
    finally:
        REQUEST_ID.reset(context_token)
