"""Tests for the ports a use case is given."""

import dataclasses

from jupiter.framework.ports import DomainPorts, Ports
from jupiter.framework.testing.sample_world import AnySampleWorld


def test_ports_hold_nothing_of_their_own() -> None:
    """An app adds what its use cases need."""
    assert dataclasses.fields(Ports) == ()


def test_domain_ports_hold_the_storage_of_the_domain(
    sample_world: AnySampleWorld,
) -> None:
    """What a use case that reads or changes the domain needs."""
    ports = DomainPorts(domain_storage_engine=sample_world.storage_engine)

    assert isinstance(ports, Ports)
    assert ports.domain_storage_engine is sample_world.storage_engine
