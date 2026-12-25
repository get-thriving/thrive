"""Tests for the signature header of a Stripe delivery."""

import pytest
from jupiter.core.commerce.sub.stripe_event.stripe_signature_header import (
    StripeSignatureHeader,
)
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import CliRealm, EventStoreRealm, WebRealm


@pytest.mark.parametrize("realm", [CliRealm, WebRealm])
def test_it_is_read_from_the_clients_as_it_came(
    realm: type[CliRealm] | type[WebRealm],
) -> None:
    """Exactly as sent, since the signature is over it."""
    assert decoded_in(
        StripeSignatureHeader, "t=1,v1=abc", realm
    ) == StripeSignatureHeader("t=1,v1=abc")


@pytest.mark.parametrize("realm", [CliRealm, WebRealm])
def test_it_must_be_text(realm: type[CliRealm] | type[WebRealm]) -> None:
    """Anything but a string is refused."""
    with pytest.raises(InputValidationError):
        decoded_in(StripeSignatureHeader, 12, realm)


def test_it_is_between_1_and_1024_characters() -> None:
    """Empty, or longer than that, is not one."""
    StripeSignatureHeader("x" * 1024)
    with pytest.raises(InputValidationError):
        StripeSignatureHeader("")
    with pytest.raises(InputValidationError):
        StripeSignatureHeader("x" * (1024 + 1))


def test_the_event_store_never_sees_it() -> None:
    """A recorded mutation masks it."""
    assert encoded_in(StripeSignatureHeader("t=1,v1=abc"), EventStoreRealm) == "******"
