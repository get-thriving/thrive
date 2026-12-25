"""Tests for the id an invite's link carries."""

import uuid

import pytest
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_new_ids_are_random_uuids() -> None:
    """Hard to guess, and never the same twice."""
    first = InviteExternalId.new_external_id()
    second = InviteExternalId.new_external_id()

    assert first != second
    assert uuid.UUID(str(first)).version == 4


def test_an_id_is_stored_as_its_text() -> None:
    """And read back, without spaces around it."""
    external_id = InviteExternalId.new_external_id()

    assert stored(external_id) == str(external_id)
    assert stored_and_read_back(external_id) == external_id
    assert read(InviteExternalId, f"  {external_id} ") == external_id


@pytest.mark.parametrize("raw", ["", "not-a-uuid", "12345"])
def test_what_is_not_a_uuid_is_refused(raw: str) -> None:
    """An invite id is always a UUID."""
    with pytest.raises(InputValidationError):
        InviteExternalId(raw)
