"""Tests for a travel wish."""

from jupiter.core.apps.vacations.sub.travel_wish.name import TravelWishName
from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def test_a_travel_wish_is_made_and_renamed() -> None:
    """In its collection."""
    wish = TravelWish.new_travel_wish(
        make_domain_context(),
        vacation_collection_ref_id=EntityId("1"),
        name=TravelWishName("Kyoto"),
    )

    same = wish.update(make_domain_context(), name=UpdateAction.do_nothing())
    renamed = wish.update(
        make_domain_context(), name=UpdateAction.change_to(TravelWishName("Osaka"))
    )

    assert wish.vacation_collection.ref_id == EntityId("1")
    assert same.name == TravelWishName("Kyoto")
    assert renamed.name == TravelWishName("Osaka")
