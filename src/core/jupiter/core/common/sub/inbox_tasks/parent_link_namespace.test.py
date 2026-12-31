"""Tests for the kinds of owner an inbox task can have."""

from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
    BIG_PLAN,
    CHORE,
    EMAIL_TASK,
    SLACK_TASK,
    TODO_TASK,
    all_parent_link_namespaces_for_workspace_sources,
    parent_link_as_owner_prefix,
    parent_link_namespace_allows_user_field_edits,
    parent_link_namespace_from_entity_link,
    parent_link_namespace_is_generated,
)
from jupiter.core.common.sub.inbox_tasks.root import ALLOWED_INBOX_TASK_OWNER_TYPES
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def test_the_namespace_of_an_owner_is_its_type_and_purpose() -> None:
    """Without its id."""
    link = EntityLink.std("Chore", EntityId("7"))

    assert parent_link_namespace_from_entity_link(link) == CHORE
    assert parent_link_as_owner_prefix(CHORE) == "Chore:std:"


def test_the_user_edits_only_the_tasks_they_make() -> None:
    """The others follow their source."""
    editable = {
        namespace
        for namespace in ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES
        if parent_link_namespace_allows_user_field_edits(namespace)
    }

    assert editable == {TODO_TASK, BIG_PLAN, SLACK_TASK, EMAIL_TASK}


def test_only_todos_and_big_plans_are_made_by_the_user() -> None:
    """Every other task is generated, email and Slack ones included."""
    generated = {
        namespace
        for namespace in ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES
        if parent_link_namespace_is_generated(namespace)
    }

    assert generated == set(ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES) - {
        TODO_TASK,
        BIG_PLAN,
    }


def test_every_owner_type_has_its_namespace() -> None:
    """And there is no other."""
    namespaces = all_parent_link_namespaces_for_workspace_sources()

    assert namespaces == frozenset(ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES)
    assert {namespace.split(":")[0] for namespace in namespaces} == (
        ALLOWED_INBOX_TASK_OWNER_TYPES
    )
