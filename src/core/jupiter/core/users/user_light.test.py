"""Tests for the light view of a user."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.core.users.name import UserName
from jupiter.core.users.user_light import UserLight
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import WebRealm


def test_a_light_user_goes_to_the_web_and_back() -> None:
    """Its id, name and email, and nothing else."""
    user = UserLight(
        ref_id=EntityId("1"),
        name=UserName("Ada"),
        email_address=EmailAddress("ada@example.com"),
    )

    encoded = encoded_in(user, WebRealm)

    assert encoded == {"ref_id": "1", "name": "Ada", "email_address": "ada@example.com"}
    assert decoded_in(UserLight, encoded, WebRealm) == user
