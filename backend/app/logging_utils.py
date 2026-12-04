"""Structured JSON logging with correlation IDs and strict PII/secret exclusion."""

import contextvars
import json
import logging
import os
from datetime import datetime, timezone

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_ALLOWED_FIELDS = {
    "event",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "lead_id",
    "conversation_id",
    "message_id",
    "job_id",
    "analysis_id",
    "status",
    "attempts",
    "error_code",
    "created",
    "deleted_leads",
    "dry_run",
}


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get(),
            "message": record.getMessage(),
        }
        extra = getattr(record, "structured", None)
        if isinstance(extra, dict):
            for key, value in extra.items():
                if key in _ALLOWED_FIELDS and value is not None:
                    payload[key] = value
        return json.dumps(payload, ensure_ascii=False)


def get_logger(name: str = "leadflow") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.propagate = False
    level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, level_name, logging.INFO))
    return logger


def log_event(event: str, *, level: int = logging.INFO, **fields: object) -> None:
    """Emit a structured log line containing only whitelisted operational metadata."""
    safe = {k: v for k, v in fields.items() if k in _ALLOWED_FIELDS and v is not None}
    safe["event"] = event
    get_logger().log(level, event, extra={"structured": safe})
