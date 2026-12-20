"""Tests for the links between persons and circles."""

from jupiter.core.apps.prm.sub.person_circle_links.root import PersonCircleLink
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_link_is_keyed_by_its_prm_person_and_circle() -> None:
    """Which is what makes it unique."""
    link = PersonCircleLink.new_link(
        make_domain_context(),
        prm_ref_id=EntityId("1"),
        person_ref_id=EntityId("2"),
        circle_ref_id=EntityId("3"),
    )

    assert link.prm.ref_id == EntityId("1")
    assert link.raw_key == (EntityId("1"), EntityId("2"), EntityId("3"))
