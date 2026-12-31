"""Domain contexts for the framework's own tests."""

from dataclasses import dataclass

from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.component_properties import ComponentProperties
from jupiter.framework.context import DomainContext
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.value import EnumValue

SAMPLE_EVENT_SOURCE = "sample-tests"


@dataclass(frozen=True)
class SampleComponentProperties(ComponentProperties):
    """A component that allows everything and is the source of every event."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        """Everything is allowed."""
        return True

    def as_event_source(self) -> str:
        """The source of the events of the framework's tests."""
        return SAMPLE_EVENT_SOURCE


def sample_ctx(
    at: Timestamp = DEFAULT_TEST_TIME, as_whom: str = "tester"
) -> DomainContext:
    """A domain context at a given time, acting for someone."""
    ctx = DomainContext.build_with_no_context_str(
        SampleComponentProperties(), TraceId.new(), at
    )
    ctx._set_context_str(as_whom)
    return ctx
