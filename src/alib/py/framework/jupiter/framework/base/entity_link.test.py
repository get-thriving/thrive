"""Tests for the link to an entity."""

import pytest
from jupiter.framework.base.entity_id import BAD_REF_ID, EntityId
from jupiter.framework.base.entity_link import (
    EntityLink,
    EntityLinkDatabaseDecoder,
    EntityLinkDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError


def test_std_builds_a_link_with_the_standard_purpose() -> None:
    """Most links are of the standard kind."""
    link = EntityLink.std("Note", EntityId("3"))

    assert link.purpose == "std"
    assert str(link) == "Note:std:3"


def test_the_placeholder_id_can_be_linked_to() -> None:
    """A link built before its entity exists points at the bad id."""
    assert str(EntityLink.std("Note", BAD_REF_ID)) == "Note:std:bad-entity-id"


@pytest.mark.parametrize(
    ("the_type", "ref_id", "purpose"),
    [
        ("", "3", "std"),
        ("Note", "not an id", "std"),
        ("Note", "3", "no spaces"),
        ("Note", "3", ""),
    ],
)
def test_a_bad_link_is_an_input_error(the_type: str, ref_id: str, purpose: str) -> None:
    """The type is needed, and the id and purpose have their own shapes."""
    with pytest.raises(InputValidationError):
        EntityLink(the_type=the_type, ref_id=EntityId(ref_id), purpose=purpose)


@pytest.mark.parametrize(
    "link",
    [
        EntityLink.std("Note", EntityId("3")),
        EntityLink(the_type="Doc", ref_id=EntityId("12"), purpose="cover-image"),
        EntityLink(the_type="a:b", ref_id=EntityId("1"), purpose="x_y"),
    ],
)
def test_the_database_codecs_round_trip(link: EntityLink) -> None:
    """A link is stored as its string form, and the type may hold colons."""
    encoded = EntityLinkDatabaseEncoder().encode(link)

    assert encoded == str(link)
    assert EntityLinkDatabaseDecoder().decode(encoded) == link


@pytest.mark.parametrize(
    "raw",
    [
        3,
        "Note",
        "Note:3",
        ":std:3",
        "Note:std:",
        "Note::3",
        "Note:std:not an id",
        "Note:bad purpose:3",
    ],
)
def test_the_database_decoder_rejects_what_is_not_a_link(raw: object) -> None:
    """Each part must be there and be well formed."""
    with pytest.raises(RealmDecodingError):
        EntityLinkDatabaseDecoder().decode(raw)  # type: ignore[arg-type]
