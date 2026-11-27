from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from app.config import settings

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
LOGGER = logging.getLogger("app")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        event = {
            "@timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "level": record.levelname,
            "service": settings.service_name,
            "environment": settings.app_env,
            "event": getattr(record, "event", "application_log"),
            "message": record.getMessage(),
        }
        for field in (
            "request_id",
            "method",
            "endpoint",
            "status_code",
            "duration_ms",
            "outcome",
            "reason",
            "exception_type",
        ):
            value = getattr(record, field, None)
            if value is not None:
                event[field] = value
        return json.dumps(event, ensure_ascii=False, separators=(",", ":"))


def configure_logging() -> None:
    level_name = settings.log_level.upper()
    level = logging.getLevelName(level_name)
    if not isinstance(level, int):
        raise ValueError(f"LOG_LEVEL no válido: {level_name}")

    LOGGER.setLevel(level)
    LOGGER.propagate = False
    if not any(isinstance(handler.formatter, JsonFormatter) for handler in LOGGER.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        LOGGER.addHandler(handler)


def log_event(
    level: int,
    event: str,
    message: str,
    **fields: Any,
) -> None:
    extra = {"event": event, **fields}
    request_id = REQUEST_ID.get()
    if request_id is not None:
        extra.setdefault("request_id", request_id)
    LOGGER.log(level, message, extra=extra)
