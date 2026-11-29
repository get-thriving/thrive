"""Verifying licenses."""

from collections.abc import Mapping
from typing import Final

import jwt
import pendulum
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.env import Env
from jupiter.core.licensing.invalid_license_token_error import (
    InvalidLicenseTokenError,
)
from jupiter.core.licensing.license_channel import LicenseChannel
from jupiter.core.licensing.license_claims import LicenseClaims
from jupiter.core.licensing.license_grace_days import LicenseGraceDays
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_issuer_name import LICENSE_ISSUER
from jupiter.core.licensing.license_jti import LicenseJti
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_seats import LicenseSeats
from jupiter.core.licensing.license_token_signer import JWT_ALGORITHM
from jupiter.core.licensing.license_token_text import LicenseTokenText
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.public_keys import trusted_public_keys
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from pendulum.tz.timezone import UTC

_HOLDER_USER_PREFIX: Final[str] = "user:"
_HOLDER_INSTANCE: Final[str] = "instance"


class LicenseTokenVerifier:
    """Verifies licenses against the public keys it trusts, by key id.

    It never makes a network call, and it does not look at whether a license is
    current: that is for the resolver, which works it out from the dates.
    """

    _trusted: Final[Mapping[LicenseKid, Ed25519PublicKey]]

    def __init__(self, trusted: Mapping[LicenseKid, Ed25519PublicKey]) -> None:
        """Constructor."""
        self._trusted = trusted

    @staticmethod
    def for_env(env: Env) -> "LicenseTokenVerifier":
        """A verifier that trusts what a build for this environment trusts."""
        return LicenseTokenVerifier(trusted_public_keys(env))

    def verify(self, token: LicenseTokenText) -> VerifiedLicense:
        """Check the signature of a license, and read what it says."""
        raw = str(token)
        try:
            header = jwt.get_unverified_header(raw)
        except jwt.PyJWTError as err:
            raise InvalidLicenseTokenError("This is not a license") from err
        if header.get("alg") != JWT_ALGORITHM:
            raise InvalidLicenseTokenError(
                "This license is not signed in a way we accept"
            )
        try:
            kid = LicenseKid(str(header.get("kid", "")))
        except InputValidationError as err:
            raise InvalidLicenseTokenError(
                "This license does not say which key signed it"
            ) from err
        public_key = self._trusted.get(kid)
        if public_key is None:
            raise InvalidLicenseTokenError(
                "This license was signed with a key this version of Thrive does not "
                "trust. Update Thrive, or check the license is meant for this install"
            )
        try:
            payload = jwt.decode(
                raw,
                public_key,
                algorithms=[JWT_ALGORITHM],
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
        return VerifiedLicense(token=token, kid=kid, claims=self._read_claims(payload))

    def _read_claims(self, payload: Mapping[str, object]) -> LicenseClaims:
        try:
            channel = LicenseChannel(str(payload["channel"]))
            holder = str(payload["holder"])
            holder_kind: LicenseHolderKind
            holder_user_ref_id: EntityId | None
            if holder == _HOLDER_INSTANCE:
                holder_kind = LicenseHolderKind.INSTANCE
                holder_user_ref_id = None
            elif holder.startswith(_HOLDER_USER_PREFIX):
                holder_kind = LicenseHolderKind.USER
                holder_user_ref_id = EntityId(
                    str(int(holder[len(_HOLDER_USER_PREFIX) :]))
                )
            else:
                raise InvalidLicenseTokenError("This license has an unknown holder")
            licensee = payload.get("licensee", {})
            if not isinstance(licensee, dict):
                raise ValueError("The licensee of a license is a name and an email")
            licensee_name = (
                LicenseeName(str(licensee["name"])) if "name" in licensee else None
            )
            licensee_email = (
                EmailAddress(str(licensee["email"])) if "email" in licensee else None
            )
            return LicenseClaims(
                jti=LicenseJti(str(payload["jti"])),
                channel=channel,
                holder_kind=holder_kind,
                holder_user_ref_id=holder_user_ref_id,
                seats=LicenseSeats(_integer(payload["seats"])),
                starts_at=_timestamp(payload["starts_at"]),
                ends_at=_timestamp(payload["ends_at"]),
                grace_days=LicenseGraceDays(_integer(payload["grace_days"])),
                licensee_name=licensee_name,
                licensee_email=licensee_email,
            )
        except InvalidLicenseTokenError:
            raise
        except (KeyError, TypeError, ValueError) as err:
            raise InvalidLicenseTokenError(
                "This license is missing something, or says something that makes no sense"
            ) from err


def _integer(raw: object) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError("A license number is a whole number")
    return raw


def _timestamp(raw: object) -> Timestamp:
    return Timestamp(pendulum.from_timestamp(_integer(raw), tz=UTC))
