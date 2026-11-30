"""A public key that checks the signatures on licenses."""

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value


@hashable_value
@only_in_realm(DatabaseRealm)
class LicensePublicKey(AtomicValue[str]):
    """An Ed25519 public key, in PEM, which checks the signature of a license.

    Not secret. It is the only place, with `LicensePrivateKey`, that deals in
    cryptography types: everything else holds these values and hands their text
    to the token library.
    """

    the_pem: str

    def _validate(self) -> None:
        try:
            key = load_pem_public_key(self.the_pem.encode("utf-8"))
        except (ValueError, TypeError) as err:
            raise InputValidationError(
                "This is not a valid PEM license verification key"
            ) from err
        if not isinstance(key, Ed25519PublicKey):
            raise InputValidationError(
                "A license verification key has to be an Ed25519 key"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_pem


class LicensePublicKeyDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[LicensePublicKey]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicensePublicKey) -> str:
        """Encode to a database primitive."""
        return value.the_pem


class LicensePublicKeyDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[LicensePublicKey]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicensePublicKey:
        """Decode from a raw string."""
        return LicensePublicKey(primitive)
