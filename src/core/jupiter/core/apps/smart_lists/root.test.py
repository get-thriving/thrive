"""Tests for a smart list."""

from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _a_smart_list() -> SmartList:
    return SmartList.new_smart_list(
        make_domain_context(),
        smart_list_collection_ref_id=EntityId("1"),
        name=SmartListName("Books"),
        icon=None,
    )


def test_a_new_smart_list_is_what_it_was_made_of() -> None:
    """In its collection, with its name and no icon."""
    smart_list = _a_smart_list()

    assert smart_list.smart_list_collection.ref_id == EntityId("1")
    assert smart_list.name == SmartListName("Books")
    assert smart_list.icon is None


def test_an_update_changes_only_what_it_names() -> None:
    """The icon can be set, and taken away."""
    smart_list = _a_smart_list()

    with_icon = smart_list.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        icon=UpdateAction.change_to(EntityIcon("📚")),
    )
    renamed = with_icon.update(
        make_domain_context(),
        name=UpdateAction.change_to(SmartListName("Films")),
        icon=UpdateAction.change_to(None),
    )

    assert with_icon.name == SmartListName("Books")
    assert with_icon.icon == EntityIcon("📚")
    assert renamed.name == SmartListName("Films")
    assert renamed.icon is None
