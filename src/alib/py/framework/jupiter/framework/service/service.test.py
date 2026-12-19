"""Tests for the service base class."""

import pytest
from jupiter.framework.service.service import Service
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)


class _Idle(Service[SamplePorts, SampleGlobalProperties, SampleServiceProperties]):
    """A service that runs and does nothing."""

    ran = False

    async def run(self) -> None:
        self.ran = True


async def test_a_service_keeps_what_it_serves_with() -> None:
    """And runs as its kind says."""
    service = _Idle(SamplePorts(), SampleGlobalProperties(), SampleServiceProperties())

    await service.run()

    assert service.ran
    assert service._ports == SamplePorts()
    assert service._global_properties == SampleGlobalProperties()
    assert service._service_properties == SampleServiceProperties()


def test_a_service_must_say_how_it_runs() -> None:
    """The base class alone is not a service."""
    with pytest.raises(TypeError, match="abstract"):
        Service(SamplePorts(), SampleGlobalProperties(), SampleServiceProperties())  # type: ignore[abstract]
