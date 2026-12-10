"""Tests that a use case's logs say which trace and mutation they belong to (ADR 0025)."""

import asyncio
import logging
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
import sentry_sdk
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.telemetry.log_context import (
    LogIdentity,
    bind_log_context,
    current_log_context,
)
from jupiter.framework.use_case import (
    BackgroundMutationUseCase,
    MutationUseCase,
    ReadonlyUseCase,
)

_LOGGER = logging.getLogger("jupiter.test.use_case")


@pytest.fixture(autouse=True)
def _own_sentry_scope() -> Iterator[None]:
    """A use case tags the Sentry scope it runs on; keep that to its own test."""
    with sentry_sdk.isolation_scope():
        yield


class _Seen:
    """What the code a use case ran could see of the log context."""

    def __init__(self) -> None:
        self.context: dict[str, str] = {}


def _context(identity: LogIdentity | None = None) -> SimpleNamespace:
    trace_id, mutation_id = TraceId.new(), MutationId.new()
    return SimpleNamespace(
        trace_id=trace_id,
        mutation_id=mutation_id,
        as_str=lambda: "test",
        log_identity=lambda: identity,
        domain_context=SimpleNamespace(
            trace_id=trace_id, mutation_id=mutation_id, event_source="test"
        ),
    )


_IDENTITY = LogIdentity(user_id="7", workspace_id="9")


class _TestMutation(MutationUseCase):  # type: ignore[type-arg]
    seen: _Seen
    identity: LogIdentity | None = None

    async def _build_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context(self.identity)

    async def _execute(self, progress_reporter: Any, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = progress_reporter, context, args
        self.seen.context = current_log_context()
        _LOGGER.info("inside the mutation")
        return "done"


class _TestBackgroundMutation(BackgroundMutationUseCase):  # type: ignore[type-arg]
    seen: _Seen

    async def _build_domain_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context().domain_context

    async def _construct_context(self, domain_context: Any) -> Any:  # type: ignore[explicit-any]
        return SimpleNamespace(
            trace_id=domain_context.trace_id,
            mutation_id=domain_context.mutation_id,
            as_str=lambda: "test",
            log_identity=lambda: None,
            domain_context=domain_context,
        )

    async def _execute(self, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = context, args
        self.seen.context = current_log_context()
        return "done"


class _TestReadonly(ReadonlyUseCase):  # type: ignore[type-arg]
    seen: _Seen
    identity: LogIdentity | None = None

    async def _build_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context(self.identity)

    async def _execute(self, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = context, args
        self.seen.context = current_log_context()
        return "done"


def _mutation_deps() -> list[Any]:  # type: ignore[explicit-any]
    return [
        MagicMock(),  # ports
        MagicMock(),  # global properties
        MagicMock(),  # time provider
        MagicMock(),  # realm codec registry
        MagicMock(),  # concept registry
        AsyncMock(),  # invocation recorder
        MagicMock(),  # progress reporter factory
    ]


def test_a_mutation_runs_and_logs_under_its_trace_and_mutation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    with caplog.at_level(logging.INFO):
        context, result = asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert result == "done"
    assert use_case.seen.context == {
        "trace_id": context.trace_id.the_trace_id,
        "mutation_id": context.mutation_id.the_mutation_id,
        "use_case": "_TestMutation",
    }


def test_the_binding_ends_with_the_use_case() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert current_log_context() == {}


def test_a_failing_mutation_is_still_recorded_and_unbound() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    async def explode(*args: Any, **kwargs: Any) -> str:  # type: ignore[explicit-any]
        _ = args, kwargs
        raise RuntimeError("boom")

    use_case._execute = explode  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="boom"):
        asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert current_log_context() == {}


def test_a_background_mutation_runs_and_logs_under_its_trace_and_mutation() -> None:
    use_case = _TestBackgroundMutation(*_mutation_deps())
    use_case.seen = _Seen()

    context, result = asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert result == "done"
    assert use_case.seen.context == {
        "trace_id": context.trace_id.the_trace_id,
        "mutation_id": context.mutation_id.the_mutation_id,
        "use_case": "_TestBackgroundMutation",
    }


def test_a_readonly_use_case_names_itself_and_keeps_the_requests_trace() -> None:
    use_case = _TestReadonly(
        MagicMock(), MagicMock(), MagicMock(), MagicMock(), AsyncMock()
    )
    use_case.seen = _Seen()

    with bind_log_context(trace_id="the-requests-trace"):
        asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context == {
        "trace_id": "the-requests-trace",
        "use_case": "_TestReadonly",
    }


def test_a_mutation_for_a_user_logs_under_the_user_and_the_workspace() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()
    use_case.identity = _IDENTITY

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context["user_id"] == "7"
    assert use_case.seen.context["workspace_id"] == "9"
    assert current_log_context() == {}


def test_a_readonly_use_case_for_a_user_logs_under_the_user_and_the_workspace() -> None:
    use_case = _TestReadonly(
        MagicMock(), MagicMock(), MagicMock(), MagicMock(), AsyncMock()
    )
    use_case.seen = _Seen()
    use_case.identity = _IDENTITY

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context["user_id"] == "7"
    assert use_case.seen.context["workspace_id"] == "9"
    assert current_log_context() == {}


def test_a_use_case_that_runs_for_no_user_names_none() -> None:
    """The system, a guest and a job are not users, and are not reported as one."""
    mutation = _TestMutation(*_mutation_deps())
    mutation.seen = _Seen()
    background = _TestBackgroundMutation(*_mutation_deps())
    background.seen = _Seen()

    asyncio.run(mutation.execute(MagicMock(), MagicMock()))
    asyncio.run(background.execute(MagicMock(), MagicMock()))

    for seen in (mutation.seen, background.seen):
        assert "user_id" not in seen.context
        assert "workspace_id" not in seen.context
