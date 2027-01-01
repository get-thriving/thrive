"""Tests for an outcome or an effort with what it is of."""

from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.testing.codecs import encoded_in
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.realm.realm import WebRealm


def test_it_can_be_just_the_measure() -> None:
    """When the user cannot see what it is of."""
    entry = InitiativeMeasureEntry(
        measure=InitiativeMeasure.new_measure(
            make_domain_context(),
            initiative_ref_id=EntityId("1"),
            role=InitiativeMeasureRole.EFFORT,
            subject=EntityLink.std("BigPlan", EntityId("7")),
            target=InitiativeBigPlanTarget.new(None),
        ),
        metric=None,
        smart_list=None,
        big_plan=None,
        habit=None,
        chore=None,
        progress=None,
    )

    raw = encoded_in(entry, WebRealm)

    assert isinstance(raw, dict)
    assert raw["big_plan"] is None
    assert raw["progress"] is None
