"""What a license says."""

from collections.abc import Mapping
from typing import Final

import pendulum
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.invalid_license_token_error import (
    InvalidLicenseTokenError,
)
from jupiter.core.licensing.license_channel import LicenseChannel
from jupiter.core.licensing.license_grace_days import LicenseGraceDays
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_jti import LicenseJti
from jupiter.core.licensing.license_seats import LicenseSeats
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value
from pendulum.tz.timezone import UTC

_HOLDER_USER_PREFIX: Final[str] = "user:"
_HOLDER_INSTANCE: Final[str] = "instance"


@value
@only_in_realm(DatabaseRealm)
class LicenseClaims(CompositeValue):
    """What a signed license says: who holds it, for how long, for how many users.

    Validity uses these dates and not the `exp` claim of a JWT, so that a library
    never rejects an expired license that we still want to show.
    """

    jti: LicenseJti
    channel: LicenseChannel
    holder_kind: LicenseHolderKind
    # Whose license it is, for a hosted one. An instance license is a bearer
    # license: any instance that accepts the file is licensed.
    holder_user_ref_id: EntityId | None
    seats: LicenseSeats
    starts_at: Timestamp
    ends_at: Timestamp
    grace_days: LicenseGraceDays
    licensee_name: LicenseeName | None
    licensee_email: EmailAddress | None

    def _validate(self) -> None:
        """Check the claims make sense together."""
        if self.holder_kind == LicenseHolderKind.USER:
            if self.holder_user_ref_id is None:
                raise InputValidationError("A user license says which user")
            if self.channel != LicenseChannel.HOSTED:
                raise InputValidationError("A user license is a hosted one")
        else:
            if self.holder_user_ref_id is not None:
                raise InputValidationError("An instance license has no user")
            if self.channel != LicenseChannel.SELF_HOSTED:
                raise InputValidationError("An instance license is a self-hosted one")
        if not self.starts_at < self.ends_at:
            raise InputValidationError("A license has to end after it starts")

    def to_token_payload(self) -> dict[str, object]:
        """What goes in the body of a token, besides who signed it."""
        payload: dict[str, object] = {
            "jti": str(self.jti),
            "channel": self.channel.value,
            "holder": (
                f"{_HOLDER_USER_PREFIX}{self.holder_user_ref_id}"
                if self.holder_kind == LicenseHolderKind.USER
                else _HOLDER_INSTANCE
            ),
            "seats": self.seats.the_seats,
            "starts_at": int(self.starts_at.the_ts.timestamp()),
            "ends_at": int(self.ends_at.the_ts.timestamp()),
            "grace_days": self.grace_days.the_days,
        }
        licensee: dict[str, str] = {}
        if self.licensee_name is not None:
            licensee["name"] = str(self.licensee_name)
        if self.licensee_email is not None:
            licensee["email"] = str(self.licensee_email)
        if len(licensee) > 0:
            payload["licensee"] = licensee
        return payload

    @staticmethod
    def from_token_payload(payload: Mapping[str, object]) -> "LicenseClaims":
        """Read what a token says. The signature is checked by the caller."""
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
