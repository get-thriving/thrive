"""Where a device gets its pushes."""

from typing import Final

from jupiter.core.notifications.push_channel import PushChannel
from jupiter.core.notifications.web_push_subscription import WebPushSubscription
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import (
    DatabaseRealm,
    EventStoreRealm,
    RealmDecoder,
    RealmDecodingError,
    RealmEncoder,
    RealmThing,
    WebRealm,
    only_in_realm,
)
from jupiter.framework.value import SecretValue, secret_value

_MASK: Final[str] = "*" * 16


@secret_value
@only_in_realm(DatabaseRealm, WebRealm, EventStoreRealm)
class PushAddress(SecretValue):
    """Where a device gets its pushes: a channel, and what it needs to reach the device.

    It is written as `web-push {...}`, with what the browser gave after the channel. It
    is masked in the mutation records and to clients, who only ever give us one.
    """

    channel: PushChannel
    # What only the channel can read.
    target: str

    @staticmethod
    def from_client(raw: str) -> "PushAddress":
        """Read the address a client gives, and check it the way its channel wants."""
        channel_raw, _, target = raw.partition(" ")
        if channel_raw != PushChannel.WEB_PUSH.value:
            raise InputValidationError("This is not a push address")
        return PushAddress(
            PushChannel.WEB_PUSH, WebPushSubscription.from_json(target).to_json()
        )

    @staticmethod
    def from_storage(raw: str) -> "PushAddress":
        """Read an address back, leaving it to its channel to check it again."""
        channel_raw, _, target = raw.partition(" ")
        return PushAddress(PushChannel(channel_raw), target)

    def to_raw(self) -> str:
        """Write the address, for storage."""
        return f"{self.channel.value} {self.target}"


class PushAddressDatabaseEncoder(RealmEncoder[PushAddress, DatabaseRealm]):
    """Encode a push address for storage."""

    def encode(self, value: PushAddress) -> RealmThing:
        """Encode to a database primitive."""
        return value.to_raw()


class PushAddressDatabaseDecoder(RealmDecoder[PushAddress, DatabaseRealm]):
    """Decode a push address from storage."""

    def decode(self, value: RealmThing) -> PushAddress:
        """Decode from a database primitive."""
        if not isinstance(value, str):
            raise RealmDecodingError("Expected a push address to be a string")
        return PushAddress.from_storage(value)


class PushAddressWebEncoder(RealmEncoder[PushAddress, WebRealm]):
    """Encode a push address for a client, which never gets to see one."""

    def encode(self, value: PushAddress) -> RealmThing:
        """Encode to a mask."""
        return _MASK


class PushAddressWebDecoder(RealmDecoder[PushAddress, WebRealm]):
    """Decode the push address a client gives."""

    def decode(self, value: RealmThing) -> PushAddress:
        """Decode from what the client sent."""
        if not isinstance(value, str):
            raise RealmDecodingError("Expected a push address to be a string")
        return PushAddress.from_client(value)


class PushAddressEventStoreEncoder(RealmEncoder[PushAddress, EventStoreRealm]):
    """Encode a push address for the mutation records, without giving it away."""

    def encode(self, value: PushAddress) -> RealmThing:
        """Encode to a mask."""
        return _MASK
