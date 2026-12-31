"""Tests for where a device gets its pushes."""

import pytest
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_channel import PushChannel
from jupiter.core.notifications.testing.builders import a_subscription, an_address
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import (
    DatabaseRealm,
    EventStoreRealm,
    RealmDecodingError,
    WebRealm,
)

_REALMS = realm_codec_registry()
_MASK = "*" * 16


def test_an_address_names_its_channel() -> None:
    """And holds what the browser gave, the same however it was written."""
    address = PushAddress.from_client(f"web-push {a_subscription()}")

    assert address.channel == PushChannel.WEB_PUSH
    assert address == PushAddress.from_client(
        f"web-push {a_subscription(somethingNew=True)}"
    )


@pytest.mark.parametrize(
    ("raw", "channel", "target"),
    [
        (f"apple {'0A' * 32}", PushChannel.APPLE, "0a" * 32),
        (f"firebase {'a:B' * 20}", PushChannel.FIREBASE, "a:B" * 20),
    ],
)
def test_the_phones_have_channels_of_their_own(
    raw: str, channel: PushChannel, target: str
) -> None:
    """Whose addresses are a token."""
    address = PushAddress.from_client(raw)

    assert address == PushAddress(channel, target)
    assert PushAddress.from_storage(address.to_raw()) == address


@pytest.mark.parametrize(
    "raw",
    ["", "web-push", "web-push {}", "apple", "apple {}", "firebase {}", "pigeon {}"],
)
def test_what_is_no_address_is_refused(raw: str) -> None:
    """Of a channel we have, and as that channel wants it."""
    with pytest.raises(InputValidationError):
        PushAddress.from_client(raw)


def test_it_is_stored_as_it_is_and_masked_everywhere_else() -> None:
    """Neither the mutation records nor a client get to see it."""
    address = an_address()

    stored = _REALMS.get_encoder(PushAddress, DatabaseRealm).encode(address)
    assert stored == address.to_raw()
    assert _REALMS.get_decoder(PushAddress, DatabaseRealm).decode(stored) == address
    assert _REALMS.get_encoder(PushAddress, WebRealm).encode(address) == _MASK
    assert _REALMS.get_encoder(PushAddress, EventStoreRealm).encode(address) == _MASK


def test_a_client_gives_one_as_a_string() -> None:
    """Checked, unlike what is read from storage, which already was."""
    decoder = _REALMS.get_decoder(PushAddress, WebRealm)

    assert decoder.decode(an_address().to_raw()) == an_address()
    with pytest.raises(InputValidationError):
        decoder.decode("web-push {}")
    with pytest.raises(RealmDecodingError):
        decoder.decode(7)
    with pytest.raises(RealmDecodingError):
        _REALMS.get_decoder(PushAddress, DatabaseRealm).decode(7)


def test_it_is_not_shown() -> None:
    """In a log or an error, say."""
    assert "fcm" not in str(an_address())
    assert "fcm" not in repr(an_address())
