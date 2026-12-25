"""Tests for a milestone of a life plan."""

from jupiter.core.apps.life_plan.sub.milestones.name import MilestoneName
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _graduation() -> Milestone:
    return Milestone.new_milestone(
        make_domain_context(),
        life_plan_ref_id=EntityId("1"),
        name=MilestoneName("Graduation"),
        aspect_ref_id=EntityId("2"),
        date=ADate.from_str("2012-06-30"),
    )


def test_a_new_milestone_is_what_it_was_made_of() -> None:
    """In its life plan, for its aspect, on its day."""
    milestone = _graduation()

    assert milestone.life_plan.ref_id == EntityId("1")
    assert milestone.name == MilestoneName("Graduation")
    assert milestone.aspect_ref_id == EntityId("2")
    assert milestone.date == ADate.from_str("2012-06-30")


def test_an_update_changes_only_what_it_names() -> None:
    """Name, day and aspect each on their own."""
    milestone = _graduation()

    renamed = milestone.update(
        make_domain_context(),
        name=UpdateAction.change_to(MilestoneName("Commencement")),
        date=UpdateAction.do_nothing(),
        aspect_ref_id=UpdateAction.do_nothing(),
    )
    moved = milestone.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        date=UpdateAction.change_to(ADate.from_str("2013-07-01")),
        aspect_ref_id=UpdateAction.change_to(EntityId("3")),
    )

    assert renamed.name == MilestoneName("Commencement")
    assert renamed.date == milestone.date
    assert renamed.aspect_ref_id == milestone.aspect_ref_id
    assert moved.name == milestone.name
    assert moved.date == ADate.from_str("2013-07-01")
    assert moved.aspect_ref_id == EntityId("3")
