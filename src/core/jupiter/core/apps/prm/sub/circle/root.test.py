"""Tests for a circle."""

from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def test_a_circle_is_made_and_renamed() -> None:
    """In a PRM, or kept as it was."""
    circle = Circle.new_circle(
        make_domain_context(), prm_ref_id=EntityId("3"), name=CircleName("Family")
    )

    renamed = circle.update(
        make_domain_context(), name=UpdateAction.change_to(CircleName("Kin"))
    )
    kept = circle.update(make_domain_context(), name=UpdateAction.do_nothing())

    assert circle.prm.ref_id == EntityId("3")
    assert renamed.name == CircleName("Kin")
    assert kept.name == CircleName("Family")
