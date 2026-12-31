"""Tests for an aspect of a life plan."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _root() -> Aspect:
    return Aspect.new_root_aspect(
        make_domain_context(), life_plan_ref_id=EntityId("1"), name=AspectName("Life")
    )


def _health() -> Aspect:
    return Aspect.new_aspect(
        make_domain_context(),
        life_plan_ref_id=EntityId("1"),
        parent_aspect_ref_id=EntityId("2"),
        name=AspectName("Health"),
    )


def test_a_root_aspect_has_no_parent_and_cannot_be_archived() -> None:
    """Nor be given a parent."""
    root = _root()

    assert root.is_root
    assert not root.is_safe_to_archive
    assert root.order_of_child_aspects == []
    with pytest.raises(Exception, match="root aspect"):
        _ = root.surely_parent_aspect_ref_id
    with pytest.raises(InputValidationError):
        root.update(
            make_domain_context(),
            name=UpdateAction.do_nothing(),
            parent_aspect_ref_id=UpdateAction.change_to(EntityId("3")),
        )


def test_an_aspect_under_another_moves_and_is_renamed() -> None:
    """Each only when asked."""
    health = _health()

    renamed = health.update(
        make_domain_context(),
        name=UpdateAction.change_to(AspectName("Body")),
        parent_aspect_ref_id=UpdateAction.do_nothing(),
    )
    moved = health.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        parent_aspect_ref_id=UpdateAction.change_to(EntityId("5")),
    )

    assert not health.is_root
    assert health.is_safe_to_archive
    assert health.surely_parent_aspect_ref_id == EntityId("2")
    assert renamed.name == AspectName("Body")
    assert renamed.parent_aspect_ref_id == EntityId("2")
    assert moved.name == AspectName("Health")
    assert moved.parent_aspect_ref_id == EntityId("5")


def test_the_children_are_kept_in_order() -> None:
    """Added at the end, taken out, and put in a new order."""
    root = _root()
    ctx = make_domain_context()

    root = root.add_child_aspect(ctx, EntityId("3"))
    root = root.add_child_aspect(ctx, EntityId("4"))
    root = root.add_child_aspect(ctx, EntityId("5"))
    assert root.order_of_child_aspects == [EntityId("3"), EntityId("4"), EntityId("5")]

    root = root.remove_child_aspect(ctx, EntityId("4"))
    assert root.order_of_child_aspects == [EntityId("3"), EntityId("5")]

    root = root.reorder_child_aspects(ctx, [EntityId("5"), EntityId("3")])
    assert root.order_of_child_aspects == [EntityId("5"), EntityId("3")]
