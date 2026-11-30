"""A license as text: the signed token."""

from typing import Final

import jwt
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.signing_keys import load_license_signing_key
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 8000

# Who signs licenses, as the `iss` claim says.
LICENSE_ISSUER: Final[str] = "get-thriving.com"
# How licenses are signed, as the `alg` header says.
LICENSE_TOKEN_ALGORITHM: Final[str] = "EdDSA"


@hashable_value
class LicenseTokenText(AtomicValue[str]):
    """A signed license, as a JWT in its compact form.

    This is also the content of a `.thrive-license` file. It says nothing
    about whether the signature is good: only `VerifiedLicense.from_license_text`
    does.
    """

    the_token: str

    def _validate(self) -> None:
        if len(self.the_token) == 0 or len(self.the_token) > _MAX_LENGTH:
            raise InputValidationError("This is not a license")
        if self.the_token.count(".") != 2 or any(c.isspace() for c in self.the_token):
            raise InputValidationError("This is not a license")

    @staticmethod
    def from_claims(
        claims: LicenseClaims, kid: LicenseKid, private_key_pem: str
    ) -> "LicenseTokenText":
        """Sign what a license says with an Ed25519 key, given in PEM.

        Only the hosted deployment holds a signing key that counts, and only its
        WebAPI and crons load it, from config. A developer's machine signs with a
        key of its own, which `mise run install` generates.

        Fails if the key is not an Ed25519 private key.
        """
        key = load_license_signing_key(private_key_pem)
        payload = {**claims.to_token_payload(), "iss": LICENSE_ISSUER}
        token = jwt.encode(
            payload,
            key,
            algorithm=LICENSE_TOKEN_ALGORITHM,
            headers={"kid": str(kid)},
        )
        return LicenseTokenText(token)

    def __str__(self) -> str:
        """The string representation."""
        return self.the_token


class LicenseTokenTextDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[LicenseTokenText]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseTokenText) -> str:
        """Encode to a database primitive."""
        return value.the_token


class LicenseTokenTextDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[LicenseTokenText]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicenseTokenText:
        """Decode from a raw string."""
        return LicenseTokenText(primitive.strip())
