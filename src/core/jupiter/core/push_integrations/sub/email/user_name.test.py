"""Tests for the name of a Email user."""

import pytest
from jupiter.core.push_integrations.sub.email.user_name import EmailUserName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError


def test_a_user_name_is_an_entity_name() -> None:
    """Stored and read back the same, and never read empty."""
    assert stored_and_read_back(EmailUserName("Ada Lovelace")) == EmailUserName(
        "Ada Lovelace"
    )
    assert read(EmailUserName, "Ada") == EmailUserName("Ada")
    with pytest.raises((InputValidationError, RealmDecodingError)):
        read(EmailUserName, "")
