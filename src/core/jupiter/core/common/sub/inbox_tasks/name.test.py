"""Tests for the name of an inbox task."""

from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.base.entity_name import EntityName


def test_it_is_an_entity_name() -> None:
    """And goes to the database and back as one."""
    name = read(InboxTaskName, "  Buy milk ")

    assert isinstance(name, EntityName)
    assert name == InboxTaskName("Buy milk")
    assert stored_and_read_back(name) == name
