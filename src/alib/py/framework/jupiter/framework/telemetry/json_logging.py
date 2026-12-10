"""Logs as one JSON object per line, for the platform's log stream (ADR 0025)."""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Final

from jupiter.framework.telemetry.log_context import CONTEXT_FIELDS, LogContextFilter

_STATIC_FIELDS: Final[tuple[str, ...]] = (
    "service",
    "environment",
    "universe",
    "instance",
    "version",
)


class JsonFormatter(logging.Formatter):
    """One JSON object per record, on one line.

    The fields a log search is by (the level, the logger, the service, the trace)
    are fields, not words in a message. A traceback goes in a field, with its
    newlines escaped, so one record is one line whatever it holds.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format the record."""
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for name in (*_STATIC_FIELDS, *CONTEXT_FIELDS):
            value = getattr(record, name, None)
            if value is not None:
                payload[name] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def prepare_json_logging(
    *, service: str, environment: str, universe: str, instance: str, version: str
) -> None:
    """Send the standard library's logging to stdout as JSON lines.

    The root logger has no other handler afterwards, so nothing is written twice
    and nothing goes out in another format.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(
        LogContextFilter(
            service=service,
            environment=environment,
            universe=universe,
            instance=instance,
            version=version,
        )
    )
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
