"""Tests for what every log line says about where it came from (ADR 0026)."""

import asyncio
from typing import Final

import pytest
import sentry_sdk
from jupiter.framework.telemetry.log_context import (
    LogIdentity,
    bind_log_context,
    current_log_context,
)

_TRACE: Final[str] = "7f8d3b2a-1c4e-4a5b-9d6f-0123456789ab"


def test_nothing_is_bound_outside_a_binding() -> None:
    """With no binding there are no fields."""
    assert current_log_context() == {}


def test_inner_bindings_add_to_outer_ones_and_go_away() -> None:
    """A use case inside a request keeps the request's trace."""
    with bind_log_context(trace_id=_TRACE):
        with bind_log_context(mutation_id="m-1", use_case="CreateThing"):
            inside = current_log_context()
        between = current_log_context()

    assert inside == {
        "trace_id": _TRACE,
        "mutation_id": "m-1",
        "use_case": "CreateThing",
    }
    assert between == {"trace_id": _TRACE}
    assert current_log_context() == {}


def test_an_inner_binding_can_override_an_outer_one() -> None:
    """The nearest binding wins, and the outer one comes back after."""
    with bind_log_context(use_case="Outer"):
        with bind_log_context(use_case="Inner"):
            assert current_log_context() == {"use_case": "Inner"}
        assert current_log_context() == {"use_case": "Outer"}


def test_context_is_reset_even_when_the_code_under_it_fails() -> None:
    """An exception does not leave the binding behind."""
    with pytest.raises(RuntimeError):
        with bind_log_context(trace_id=_TRACE):
            raise RuntimeError("boom")

    assert current_log_context() == {}


def test_context_follows_the_task_and_does_not_leak_between_tasks() -> None:
    """A child task inherits the bindings and siblings keep their own."""
    seen: dict[str, dict[str, str]] = {}

    async def worker(name: str, trace_id: str) -> None:
        with bind_log_context(trace_id=trace_id):
            await asyncio.sleep(0)  # Let the other task run in between.
            seen[name] = current_log_context()

    async def parent() -> None:
        with bind_log_context(trace_id=_TRACE, use_case="Parent"):

            async def child() -> None:
                seen["child"] = current_log_context()

            await asyncio.gather(
                asyncio.create_task(child()),
                worker("a", "trace-a"),
                worker("b", "trace-b"),
            )

    asyncio.run(parent())

    assert seen["child"] == {"trace_id": _TRACE, "use_case": "Parent"}
    assert seen["a"]["trace_id"] == "trace-a"
    assert seen["b"]["trace_id"] == "trace-b"


def test_an_identity_binds_the_user_and_its_tags() -> None:
    """Logs say whom a use case ran for, by id and tags only."""
    identity = LogIdentity(user_id="u-1", tags={"group_id": "g-1"})

    # Its own scope, for the identity stays on the Sentry scope after the block.
    with sentry_sdk.isolation_scope(), bind_log_context(identity=identity):
        bound = current_log_context()

    assert bound == {"user_id": "u-1", "group_id": "g-1"}
    assert current_log_context() == {}


def test_an_issue_is_found_from_its_logs_by_trace_and_mutation() -> None:
    """The same fields are tags on the Sentry scope."""
    with sentry_sdk.isolation_scope() as scope:
        with bind_log_context(trace_id=_TRACE, mutation_id="m-1", use_case="X"):
            tags = dict(scope._tags)

    assert tags["trace_id"] == _TRACE
    assert tags["mutation_id"] == "m-1"
    # So is the use case's name, which finds and counts the issues of one.
    assert tags["use_case"] == "X"


def test_an_identity_is_the_sentry_user_and_stays_after_the_block() -> None:
    """An error reported outside the block still says whom it hit."""
    identity = LogIdentity(user_id="u-1", tags={"group_id": "g-1"})

    with sentry_sdk.isolation_scope() as scope:
        with bind_log_context(identity=identity):
            pass
        user = scope._user
        tags = dict(scope._tags)

    assert user == {"id": "u-1"}
    assert tags["group_id"] == "g-1"
