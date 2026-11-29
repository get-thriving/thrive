"""A license whose signature checked out."""

from collections.abc import Mapping

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jupiter.core.licensing.invalid_license_token_error import (
    InvalidLicenseTokenError,
)
from jupiter.core.licensing.license_claims import LicenseClaims
from jupiter.core.licensing.license_issuer_name import LICENSE_ISSUER
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_token_algorithm import LICENSE_TOKEN_ALGORITHM
from jupiter.core.licensing.license_token_text import LicenseTokenText
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class VerifiedLicense(CompositeValue):
    """A license whose signature checked out, with what it says."""

    token: LicenseTokenText
    kid: LicenseKid
    claims: LicenseClaims

    @staticmethod
    def from_license_text(
        text: LicenseTokenText, trusted: Mapping[LicenseKid, Ed25519PublicKey]
    ) -> "VerifiedLicense":
        """Check the signature of a license against the keys trusted, by key id.

        It never makes a network call, and it does not look at whether a license
        is current: that is for the access service, which works it out from the
        dates. Raises `InvalidLicenseTokenError` for one that is malformed,
        signed with a key we don't trust, or forged.
        """
        raw = str(text)
        try:
            header = jwt.get_unverified_header(raw)
        except jwt.PyJWTError as err:
            raise InvalidLicenseTokenError("This is not a license") from err
        if header.get("alg") != LICENSE_TOKEN_ALGORITHM:
            raise InvalidLicenseTokenError(
                "This license is not signed in a way we accept"
            )
        try:
            kid = LicenseKid(str(header.get("kid", "")))
        except InputValidationError as err:
            raise InvalidLicenseTokenError(
                "This license does not say which key signed it"
            ) from err
        public_key = trusted.get(kid)
        if public_key is None:
            raise InvalidLicenseTokenError(
                "This license was signed with a key this version of Thrive does not "
                "trust. Update Thrive, or check the license is meant for this install"
            )
        try:
            payload = jwt.decode(
                raw,
                public_key,
                algorithms=[LICENSE_TOKEN_ALGORITHM],
                issuer=LICENSE_ISSUER,
                options={
                    "verify_exp": False,
                    "verify_nbf": False,
                    "verify_iat": False,
                    "require": ["jti", "iss"],
                },
            )
        except jwt.InvalidSignatureError as err:
            raise InvalidLicenseTokenError(
                "The signature of this license does not check out"
            ) from err
        except jwt.PyJWTError as err:
            raise InvalidLicenseTokenError("This license is not valid") from err
        return VerifiedLicense(
            token=text, kid=kid, claims=LicenseClaims.from_token_payload(payload)
        )
