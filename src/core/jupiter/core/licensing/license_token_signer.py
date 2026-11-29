"""Signing licenses."""

from typing import Final

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from jupiter.core.licensing.license_claims import LicenseClaims
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_issuer_name import LICENSE_ISSUER
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_token_text import LicenseTokenText

JWT_ALGORITHM: Final[str] = "EdDSA"


class LicenseTokenSigner:
    """Signs licenses with an Ed25519 key.

    Only the hosted deployment holds a signing key that counts, and only its
    WebAPI and crons load it, from config. In development there is a key
    committed to the repository for signing development licenses.
    """

    _kid: Final[LicenseKid]
    _private_key: Final[Ed25519PrivateKey]

    def __init__(self, kid: LicenseKid, private_key_pem: str) -> None:
        """Constructor. Fails if the key is not an Ed25519 private key in PEM."""
        try:
            key = load_pem_private_key(private_key_pem.encode("utf-8"), password=None)
        except (ValueError, TypeError) as err:
            raise Exception("The license signing key is not a valid PEM key") from err
        if not isinstance(key, Ed25519PrivateKey):
            raise Exception("The license signing key has to be an Ed25519 key")
        self._kid = kid
        self._private_key = key

    @property
    def kid(self) -> LicenseKid:
        """The id of the key this signs with."""
        return self._kid

    def sign(self, claims: LicenseClaims) -> LicenseTokenText:
        """Sign what a license says."""
        payload: dict[str, object] = {
            "jti": str(claims.jti),
            "iss": LICENSE_ISSUER,
            "channel": claims.channel.value,
            "holder": (
                f"user:{claims.holder_user_ref_id}"
                if claims.holder_kind == LicenseHolderKind.USER
                else "instance"
            ),
            "seats": claims.seats.the_seats,
            "starts_at": int(claims.starts_at.the_ts.timestamp()),
            "ends_at": int(claims.ends_at.the_ts.timestamp()),
            "grace_days": claims.grace_days.the_days,
        }
        licensee: dict[str, str] = {}
        if claims.licensee_name is not None:
            licensee["name"] = str(claims.licensee_name)
        if claims.licensee_email is not None:
            licensee["email"] = str(claims.licensee_email)
        if len(licensee) > 0:
            payload["licensee"] = licensee
        token = jwt.encode(
            payload,
            self._private_key,
            algorithm=JWT_ALGORITHM,
            headers={"kid": str(self._kid)},
        )
        return LicenseTokenText(token)
