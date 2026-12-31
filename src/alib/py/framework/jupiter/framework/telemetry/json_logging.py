"""Logs as one JSON object per line, for the platform's log stream (ADR 0026)."""

import json
import logging
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Final

from jupiter.framework.telemetry.log_context import current_log_context


class JsonFormatter(logging.Formatter):
    """One JSON object per record, on one line.

    The fields a log search is by (the level, the logger, the service, the trace)
    are fields, not words in a message. A traceback goes in a field, with its
    newlines escaped, so one record is one line whatever it holds.

    Every line carries the ``fields`` it was made with, which say what the program
    is, and what the code was doing when it logged (see ``bind_log_context``),
    which it reads when the record is formatted: on the handler, in the task that
    logged, so any logger's records carry them without a call site passing them.
    """

    _fields: Final[dict[str, str]]

    def __init__(self, fields: Mapping[str, str] | None = None) -> None:
        """Constructor."""
        super().__init__()
        self._fields = dict(fields or {})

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
        payload.update(self._fields)
        payload.update(current_log_context())
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def prepare_json_logging(*, fields: Mapping[str, str]) -> None:
    """Send the standard library's logging to stdout as JSON lines.

    Every line carries ``fields``, such as the service and its version. The root
    logger has no other handler afterwards, so nothing is written twice and
    nothing goes out in another format.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(fields))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
