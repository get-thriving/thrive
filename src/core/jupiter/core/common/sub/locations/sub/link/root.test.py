"""Tests for the link between an entity and its locations."""

import pytest
from jupiter.core.common.sub.locations.sub.link.root import (
    ALLOWED_LOCATION_LINK_OWNER_TYPES,
    OWNERS_ALLOWING_MULTIPLE_LOCATIONS,
    LocationLink,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_CHORE = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("5"))
_VACATION = EntityLink.std(NamedEntityTag.VACATION.value, EntityId("6"))


def _link(owner: EntityLink, *ref_ids: str) -> LocationLink:
    return LocationLink.new_location_link(
        make_domain_context(), EntityId("2"), owner, [EntityId(r) for r in ref_ids]
    )


def test_a_link_holds_the_locations_of_its_owner_once_each() -> None:
    """In the order given, without repeats."""
    link = _link(_VACATION, "10", "11", "10")

    assert link.owner == _VACATION
    assert link.locations_ref_ids == [EntityId("10"), EntityId("11")]


@pytest.mark.parametrize("owner_type", sorted(OWNERS_ALLOWING_MULTIPLE_LOCATIONS))
def test_vacations_and_travel_wishes_can_have_many_locations(owner_type: str) -> None:
    """A trip goes to many places."""
    link = _link(EntityLink.std(owner_type, EntityId("6")), "10", "11")

    assert len(link.locations_ref_ids) == 2


def test_other_entities_have_one_location_at_most() -> None:
    """A chore happens in one place."""
    assert _link(_CHORE, "10", "10").locations_ref_ids == [EntityId("10")]
    with pytest.raises(InputValidationError, match="multiple locations"):
        _link(_CHORE, "10", "11")


def test_only_some_entities_can_have_locations() -> None:
    """Those a place makes sense for."""
    with pytest.raises(InputValidationError, match="Invalid location link owner"):
        _link(EntityLink.std(NamedEntityTag.METRIC.value, EntityId("5")))


def test_the_entities_that_can_have_locations_are_tags() -> None:
    """Each is the name of an entity."""
    assert all(
        NamedEntityTag.is_valid(owner) for owner in ALLOWED_LOCATION_LINK_OWNER_TYPES
    )
    assert OWNERS_ALLOWING_MULTIPLE_LOCATIONS <= ALLOWED_LOCATION_LINK_OWNER_TYPES


def test_the_owner_must_be_a_standard_link() -> None:
    """Not a link for some other purpose."""
    with pytest.raises(InputValidationError, match="purpose must be 'std'"):
        _link(EntityLink(NamedEntityTag.CHORE.value, EntityId("5"), "other"))


def test_the_locations_can_be_changed_within_the_same_rules() -> None:
    """Or kept."""
    link = _link(_CHORE, "10")

    changed = link.update(
        make_domain_context(), UpdateAction.change_to([EntityId("12")])
    )
    kept = changed.update(make_domain_context(), UpdateAction.do_nothing())

    assert changed.locations_ref_ids == [EntityId("12")]
    assert kept.locations_ref_ids == [EntityId("12")]
    with pytest.raises(InputValidationError, match="multiple locations"):
        link.update(
            make_domain_context(),
            UpdateAction.change_to([EntityId("12"), EntityId("13")]),
        )
