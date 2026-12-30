"""The key that Thrive signs its web pushes with."""

import base64
import binascii
from dataclasses import dataclass, field

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from jupiter.core.notifications.impl.web_push_encryption import uncompressed_point


@dataclass(frozen=True)
class WebPushKey:
    """The key that Thrive signs its web pushes with (VAPID, RFC 8292).

    A browser subscribes with the public half, and its push service then takes only what
    the private half signed. If the key is lost or changed, every browser has to turn
    notifications on again.
    """

    private_key: ec.EllipticCurvePrivateKey = field(repr=False)

    @staticmethod
    def from_base64url(raw: str) -> "WebPushKey":
        """Read a key from the 32 bytes of its private half, as most tools give it."""
        try:
            number = base64.b64decode(
                raw.rstrip("=") + "=" * (-len(raw.rstrip("=")) % 4),
                altchars=b"-_",
                validate=True,
            )
            if len(number) != 32:
                raise ValueError("Wrong length")
            return WebPushKey(
                ec.derive_private_key(int.from_bytes(number, "big"), ec.SECP256R1())
            )
        except (binascii.Error, ValueError) as err:
            # Without what it was, as this ends up in a log.
            raise Exception(
                "The web push key must be the 32 bytes of a P-256 key, in base64url"
            ) from err

    @staticmethod
    def generate() -> "WebPushKey":
        """Make a new key."""
        return WebPushKey(ec.generate_private_key(ec.SECP256R1()))

    @property
    def private_key_pem(self) -> str:
        """The private half, as what signs with it wants it."""
        return self.private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode()

    @property
    def private_key_base64url(self) -> str:
        """The private half, as it is configured."""
        number = self.private_key.private_numbers().private_value
        return _to_base64url(number.to_bytes(32, "big"))

    @property
    def public_key_base64url(self) -> str:
        """The public half, as a browser wants it."""
        return _to_base64url(uncompressed_point(self.private_key.public_key()))


def _to_base64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
