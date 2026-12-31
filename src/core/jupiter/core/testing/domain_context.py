"""A domain context for building and changing entities in a test, with no database."""

from jupiter.core.testing.component_properties import make_component_properties
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def make_domain_context(
    at: Timestamp = DEFAULT_TEST_TIME,
    context_str: str = "user:1+workspace:1",
) -> DomainContext:
    """A context for a mutation by a user, at the tests' time unless told otherwise."""
    ctx = DomainContext.build_with_no_context_str(
        make_component_properties(), TraceId.new(), at
    )
    ctx._set_context_str(context_str)
    return ctx
