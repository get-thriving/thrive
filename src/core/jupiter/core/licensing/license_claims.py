"""What a license says."""

from jupiter.core.common.email_address import EmailAddress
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
