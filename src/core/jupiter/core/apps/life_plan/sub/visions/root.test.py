"""Tests for a vision of a life plan."""

from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.status import VisionStatus
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_new_vision_is_a_draft_named_for_its_day() -> None:
    """In its life plan."""
    vision = Vision.new_draft_vision(
        make_domain_context(), life_plan_ref_id=EntityId("1")
    )

    assert vision.life_plan.ref_id == EntityId("1")
    assert vision.status == VisionStatus.DRAFT
    assert str(vision.name) == "Vision for 2026-06-15"


def test_a_vision_becomes_active_then_old() -> None:
    """Nothing else about it changes."""
    draft = Vision.new_draft_vision(
        make_domain_context(), life_plan_ref_id=EntityId("1")
    )

    active = draft.mark_as_active(make_domain_context())
    old = active.mark_as_old(make_domain_context())

    assert active.status == VisionStatus.ACTIVE
    assert old.status == VisionStatus.OLD
    assert old.name == draft.name
    assert old.life_plan == draft.life_plan
