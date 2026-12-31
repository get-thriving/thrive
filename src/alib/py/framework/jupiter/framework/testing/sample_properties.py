"""Ports and properties for the framework's service and app form tests.

They hold nothing: the framework's services only carry them for the use cases
and webhooks they serve, and the tests need no more than something to carry.
"""

from dataclasses import dataclass

from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.ports import Ports
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.value import EnumValue


@dataclass(frozen=True)
class SamplePorts(Ports):
    """No ports."""


@dataclass(frozen=True)
class SampleGlobalProperties(GlobalProperties):
    """Global properties that allow everything."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        """Everything is allowed."""
        return True


@dataclass(frozen=True)
class SampleServiceProperties(ServiceProperties):
    """No service properties."""
