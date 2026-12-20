"""Tests for a milestone of a big plan."""

from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def _a_milestone() -> BigPlanMilestone:
    return BigPlanMilestone.new_big_plan_milestone(
        make_domain_context(),
        big_plan_ref_id=EntityId("4"),
        date=ADate.from_str("2026-07-01"),
        name=EntityName("Boxes packed"),
    )


def test_a_new_milestone_is_what_it_was_made_of() -> None:
    """Of its big plan, on its day."""
    milestone = _a_milestone()

    assert milestone.big_plan.ref_id == EntityId("4")
    assert milestone.date == ADate.from_str("2026-07-01")
    assert milestone.name == EntityName("Boxes packed")


def test_an_update_changes_only_what_it_names() -> None:
    """The name, the date, or both."""
    milestone = _a_milestone()

    moved = milestone.update(
        make_domain_context(),
        date=UpdateAction.change_to(ADate.from_str("2026-07-05")),
        name=UpdateAction.do_nothing(),
    )
    renamed = milestone.update(
        make_domain_context(),
        date=UpdateAction.do_nothing(),
        name=UpdateAction.change_to(EntityName("Van booked")),
    )

    assert moved.date == ADate.from_str("2026-07-05")
    assert moved.name == EntityName("Boxes packed")
    assert renamed.date == ADate.from_str("2026-07-01")
    assert renamed.name == EntityName("Van booked")
