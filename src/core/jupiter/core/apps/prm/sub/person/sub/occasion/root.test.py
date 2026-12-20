"""Tests for an occasion."""

from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.scheduling_params import build_scheduling_params
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _leap_day_birthday() -> Occasion:
    return Occasion.new_occasion(
        make_domain_context(),
        person_ref_id=EntityId("5"),
        kind=OccasionKind.BIRTHDAY,
        name=OccasionName("Birthday"),
        date=Birthday.build(29, 2),
        scheduling_params=build_scheduling_params(None, None, None),
    )


def test_an_occasion_falls_on_its_day_in_any_year() -> None:
    """On the 28th of February when the year has no 29th."""
    occasion = _leap_day_birthday()

    assert occasion.person.ref_id == EntityId("5")
    assert occasion.date_in_year(ADate.from_str("2028-06-01")) == ADate.from_str(
        "2028-02-29"
    )
    assert occasion.date_in_year(ADate.from_str("2026-06-15")) == ADate.from_str(
        "2026-02-28"
    )


def test_an_occasion_is_updated_or_kept_as_it_was() -> None:
    """Field by field."""
    occasion = _leap_day_birthday()

    changed = occasion.update(
        make_domain_context(),
        kind=UpdateAction.change_to(OccasionKind.ANNIVERSARY),
        name=UpdateAction.change_to(OccasionName("Wedding")),
        date=UpdateAction.change_to(Birthday.build(1, 6)),
        scheduling_params=UpdateAction.do_nothing(),
    )
    kept = occasion.update(
        make_domain_context(),
        kind=UpdateAction.do_nothing(),
        name=UpdateAction.do_nothing(),
        date=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert (changed.kind, changed.name, changed.date) == (
        OccasionKind.ANNIVERSARY,
        OccasionName("Wedding"),
        Birthday.build(1, 6),
    )
    assert (kept.kind, kept.name, kept.date) == (
        occasion.kind,
        occasion.name,
        occasion.date,
    )
