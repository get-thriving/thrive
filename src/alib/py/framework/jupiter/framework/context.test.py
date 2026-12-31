"""Tests for the domain context."""

from dataclasses import dataclass

from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.component_properties import ComponentProperties
from jupiter.framework.context import DomainContext
from jupiter.framework.value import EnumValue


@dataclass(frozen=True)
class _Component(ComponentProperties):
    """A component that says where it is."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        """Everything."""
        return True

    def as_event_source(self) -> str:
        """Its event source."""
        return "the-component"


def test_a_context_with_no_context_str_is_the_systems() -> None:
    """A context built by an app on its own acts as the system."""
    trace_id = TraceId.new()
    now = Timestamp.from_components(2026, 6, 15, 9, 0)

    ctx = DomainContext.build_with_no_context_str(_Component(), trace_id, now)

    assert ctx.trace_id == trace_id
    assert ctx.event_source == "the-component"
    assert ctx.action_timestamp == now
    assert ctx.context_str == "system"


def test_each_context_is_a_new_mutation() -> None:
    """Two contexts are two mutations, even in one trace."""
    trace_id = TraceId.new()
    now = Timestamp.from_components(2026, 6, 15, 9, 0)

    first = DomainContext.build_with_no_context_str(_Component(), trace_id, now)
    second = DomainContext.build_with_no_context_str(_Component(), trace_id, now)

    assert first.mutation_id != second.mutation_id


def test_the_context_str_can_be_set() -> None:
    """A subclass names whom the context acts for."""
    ctx = DomainContext.build_with_no_context_str(
        _Component(), TraceId.new(), Timestamp.from_components(2026, 6, 15, 9, 0)
    )

    ctx._set_context_str("user:1")

    assert ctx.context_str == "user:1"
