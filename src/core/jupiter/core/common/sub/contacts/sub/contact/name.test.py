"""Tests for contact name."""

import pytest
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.framework.errors import InputValidationError


def test_construction() -> None:
    contact_name = ContactName("Ada Lovelace")
    assert str(contact_name) == "Ada Lovelace"


def test_spaces_are_collapsed_and_a_blank_name_is_refused() -> None:
    """A name has to have something in it."""
    assert str(ContactName("  Ada   Lovelace ")) == "Ada Lovelace"
    with pytest.raises(InputValidationError, match="non-empty"):
        ContactName("   ")
