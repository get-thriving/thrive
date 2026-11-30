"""A private key that signs licenses."""

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
    load_pem_private_key,
)
from jupiter.core.licensing.public_key import LicensePublicKey
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import SecretValue, secret_value


@secret_value
@only_in_realm(DatabaseRealm)
class LicensePrivateKey(SecretValue):
    """An Ed25519 private key, in PEM, which signs licenses.

    Only the hosted deployment holds one that counts, and only its WebAPI and
    crons load it, from config. A developer's machine has one of its own, which
    `mise run install` generates. It is never stored, and it never shows when
    printed.
    """

    the_pem: str

    def __post_init__(self) -> None:
        """Check it is an Ed25519 private key."""
        try:
            key = load_pem_private_key(self.the_pem.encode("utf-8"), password=None)
        except (ValueError, TypeError) as err:
            raise InputValidationError(
                "The license signing key is not a valid PEM key"
            ) from err
        if not isinstance(key, Ed25519PrivateKey):
            raise InputValidationError(
                "The license signing key has to be an Ed25519 key"
            )

    @staticmethod
    def generate() -> "LicensePrivateKey":
        """Make a new key."""
        return LicensePrivateKey(
            Ed25519PrivateKey.generate()
            .private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
            .decode("utf-8")
        )

    def public_key(self) -> LicensePublicKey:
        """The public half, which checks what this signs."""
        key = load_pem_private_key(self.the_pem.encode("utf-8"), password=None)
        assert isinstance(key, Ed25519PrivateKey)  # Checked when it was made.
        return LicensePublicKey(
            key.public_key()
            .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
            .decode("utf-8")
        )
