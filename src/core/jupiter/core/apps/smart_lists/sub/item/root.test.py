"""Tests for a smart list item."""

from typing import Any

from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.common.url import URL
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.update_action import UpdateAction


def _an_item() -> SmartListItem:
    return SmartListItem.new_smart_list_item(
        make_domain_context(),
        smart_list_ref_id=EntityId("1"),
        name=SmartListItemName("Dune"),
        is_done=False,
        url=URL("https://example.com/dune"),
    )


def _update(
    item: SmartListItem, at: Timestamp, **changes: UpdateAction[Any]
) -> SmartListItem:
    fields: dict[str, UpdateAction[Any]] = {
        "name": UpdateAction.do_nothing(),
        "is_done": UpdateAction.do_nothing(),
        "url": UpdateAction.do_nothing(),
        **changes,
    }
    return item.update(make_domain_context(at), **fields)


def test_a_new_item_is_what_it_was_made_of() -> None:
    """In its list, with its name, doneness and link."""
    item = _an_item()

    assert item.smart_list.ref_id == EntityId("1")
    assert item.name == SmartListItemName("Dune")
    assert not item.is_done
    assert item.completed_time is None
    assert item.url == URL("https://example.com/dune")


def test_an_update_changes_only_what_it_names() -> None:
    """The link can be taken away."""
    item = _an_item()

    done = item.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        is_done=UpdateAction.change_to(True),
        url=UpdateAction.change_to(None),
    )

    assert done.name == item.name
    assert done.is_done
    assert done.url is None


def test_an_item_keeps_when_it_was_first_done() -> None:
    """Until it is no longer done."""
    monday = Timestamp.from_components(2026, 6, 15, 9, 0)
    tuesday = Timestamp.from_components(2026, 6, 16, 9, 0)

    done = _update(_an_item(), monday, is_done=UpdateAction.change_to(True))
    renamed = _update(
        done, tuesday, name=UpdateAction.change_to(SmartListItemName("Dune Messiah"))
    )
    undone = _update(renamed, tuesday, is_done=UpdateAction.change_to(False))

    assert done.completed_time == monday
    assert renamed.completed_time == monday
    assert undone.completed_time is None


def test_an_item_can_be_made_done() -> None:
    """It was done when it was made."""
    monday = Timestamp.from_components(2026, 6, 15, 9, 0)

    item = SmartListItem.new_smart_list_item(
        make_domain_context(monday),
        smart_list_ref_id=EntityId("1"),
        name=SmartListItemName("Dune"),
        is_done=True,
        url=None,
    )

    assert item.completed_time == monday
