"""What every log line says about where it came from (ADR 0025).

A log line on its own says what happened; it takes the trace and the mutation to
say for whom, and which of the thousand requests that minute. They are not
passed to each call site: the entry points bind them for the duration of a
request or a use case, and a logging filter reads them back, so any log line
written under them carries them, whatever logged it.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Final

import sentry_sdk

_TRACE_ID: Final[ContextVar[str | None]] = ContextVar("log_trace_id", default=None)
_MUTATION_ID: Final[ContextVar[str | None]] = ContextVar(
    "log_mutation_id", default=None
)
_USE_CASE: Final[ContextVar[str | None]] = ContextVar("log_use_case", default=None)

# The fields of a record that come from the context, as they are named in a log
# line and as tags on a Sentry event, which is how one is found from the other.
CONTEXT_FIELDS: Final[tuple[str, ...]] = ("trace_id", "mutation_id", "use_case")


@contextmanager
def bind_log_context(
    *,
    trace_id: str | None = None,
    mutation_id: str | None = None,
    use_case: str | None = None,
) -> Iterator[None]:
    """Say, for what runs inside, which trace, mutation and use case it is part of.

    What is not given stays as an outer binding left it, so a use case inside a
    request keeps the request's trace. The bindings follow the task, not the
    thread: a task started inside inherits them, and a sibling does not see them.
    """
    tokens = []
    if trace_id is not None:
        tokens.append((_TRACE_ID, _TRACE_ID.set(trace_id)))
        sentry_sdk.set_tag("trace_id", trace_id)
    if mutation_id is not None:
        tokens.append((_MUTATION_ID, _MUTATION_ID.set(mutation_id)))
        sentry_sdk.set_tag("mutation_id", mutation_id)
    if use_case is not None:
        tokens.append((_USE_CASE, _USE_CASE.set(use_case)))
    try:
        yield
    finally:
        for var, token in reversed(tokens):
            var.reset(token)


def current_log_context() -> dict[str, str]:
    """The fields bound right now, leaving out those that are not."""
    fields = {
        "trace_id": _TRACE_ID.get(),
        "mutation_id": _MUTATION_ID.get(),
        "use_case": _USE_CASE.get(),
    }
    return {name: value for name, value in fields.items() if value is not None}


class LogContextFilter(logging.Filter):
    """Stamps every record with what the program is and what it is doing.

    On a handler, not a logger, so that it sees the records of every logger.
    """

    _static_fields: Final[dict[str, str]]

    def __init__(
        self, *, service: str, environment: str, instance: str, version: str
    ) -> None:
        """Constructor."""
        super().__init__()
        self._static_fields = {
            "service": service,
            "environment": environment,
            "instance": instance,
            "version": version,
        }

    def filter(self, record: logging.LogRecord) -> bool:
        """Add the fields to the record, and let it through."""
        for name, value in self._static_fields.items():
            setattr(record, name, value)
        for name, value in current_log_context().items():
            setattr(record, name, value)
        return True
