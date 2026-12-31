"""Tests for the name of a published entity."""

from jupiter.core.common.sub.publish.sub.entity.name import PublishEntityName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.base.entity_name import EntityName


def test_it_is_an_entity_name() -> None:
    """And goes to the database and back as one."""
    name = read(PublishEntityName, "  My chore ")

    assert isinstance(name, EntityName)
    assert name == PublishEntityName("My chore")
    assert stored_and_read_back(name) == name
