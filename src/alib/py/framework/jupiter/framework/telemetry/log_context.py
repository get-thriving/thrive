"""What every log line says about where it came from (ADR 0026).

A log line on its own says what happened; it takes the trace and the mutation to
say for whom, and which of the thousand requests that minute. They are not
passed to each call site: the entry points bind them for the duration of a
request or a use case, and the JSON log formatter and the Sentry log scrubber
read them back, so any log line written under them carries them, whatever
logged it.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Final

import sentry_sdk

_TRACE_ID: Final[ContextVar[str | None]] = ContextVar("log_trace_id", default=None)
_MUTATION_ID: Final[ContextVar[str | None]] = ContextVar(
    "log_mutation_id", default=None
)
_USE_CASE: Final[ContextVar[str | None]] = ContextVar("log_use_case", default=None)
_USER_ID: Final[ContextVar[str | None]] = ContextVar("log_user_id", default=None)
_IDENTITY_TAGS: Final[ContextVar[Mapping[str, str] | None]] = ContextVar(
    "log_identity_tags", default=None
)


@dataclass(frozen=True)
class LogIdentity:
    """Who a use case runs for, as far as logs and error reports say it.

    The opaque id of the user, which a report counts who a failure hits by, and
    the tags a project adds to say more of who it is, such as what the user is a
    member of, by id too. Never an email, a name or an address, and never the
    sentinels for the system or a guest: where there is no user, there is no
    identity.
    """

    user_id: str
    tags: Mapping[str, str] = field(default_factory=dict)


@contextmanager
def bind_log_context(
    *,
    trace_id: str | None = None,
    mutation_id: str | None = None,
    use_case: str | None = None,
    identity: LogIdentity | None = None,
) -> Iterator[None]:
    """Say, for what runs inside, which trace, mutation and use case it is part of.

    What is not given stays as an outer binding left it, so a use case inside a
    request keeps the request's trace. The bindings follow the task, not the
    thread: a task started inside inherits them, and a sibling does not see them.
    """
    tokens = []
    tags_token = None
    if trace_id is not None:
        tokens.append((_TRACE_ID, _TRACE_ID.set(trace_id)))
        sentry_sdk.set_tag("trace_id", trace_id)
    if mutation_id is not None:
        tokens.append((_MUTATION_ID, _MUTATION_ID.set(mutation_id)))
        sentry_sdk.set_tag("mutation_id", mutation_id)
    if use_case is not None:
        tokens.append((_USE_CASE, _USE_CASE.set(use_case)))
        # A tag, so that the issues of one use case are found, and counted, by name.
        sentry_sdk.set_tag("use_case", use_case)
    if identity is not None:
        tags = dict(identity.tags)
        tokens.append((_USER_ID, _USER_ID.set(identity.user_id)))
        tags_token = _IDENTITY_TAGS.set(tags)
        # The user is what Sentry counts affected users by. It is the id and
        # nothing else, which the scrubbers hold to. The rest are tags. They stay
        # on the scope after the block, as the trace does, so an error raised
        # inside, which is reported by whatever catches it outside, still says
        # whom it hit.
        sentry_sdk.set_user({"id": identity.user_id})
        for name, value in tags.items():
            sentry_sdk.set_tag(name, value)
    try:
        yield
    finally:
        if tags_token is not None:
            _IDENTITY_TAGS.reset(tags_token)
        for var, token in reversed(tokens):
            var.reset(token)


def current_log_context() -> dict[str, str]:
    """The fields bound right now, leaving out those that are not.

    They are named as they are in a log line and as tags on a Sentry event, which
    is how one is found from the other.
    """
    fields = {
        "trace_id": _TRACE_ID.get(),
        "mutation_id": _MUTATION_ID.get(),
        "use_case": _USE_CASE.get(),
        "user_id": _USER_ID.get(),
    }
    found = {name: value for name, value in fields.items() if value is not None}
    found.update(_IDENTITY_TAGS.get() or {})
    return found
