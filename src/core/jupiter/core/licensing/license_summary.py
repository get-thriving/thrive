"""What an admin sees about a license."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.license import License
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class LicenseSummary(CompositeValue):
    """What an admin sees about a license, with where it is in its life.

    The token is left out: nobody needs to see it, and it is not to be handed
    around.
    """

    ref_id: EntityId
    jti: LicenseJti
    holder_kind: LicenseHolderKind
    channel: LicenseChannel
    source: LicenseSource
    # What was decided about it: active, superseded or revoked.
    status: LicenseStatus
    # What it gives at the time, or None if it is not in force.
    state: AccessState | None
    seats: LicenseSeats
    starts_at: Timestamp
    ends_at: Timestamp
    grace_days: LicenseGraceDays
    grace_ends_at: Timestamp
    licensee_name: LicenseeName | None
    licensee_email: EmailAddress | None
    installed_time: Timestamp

    @staticmethod
    def from_license(installed: License, right_now: Timestamp) -> "LicenseSummary":
        """Build the summary of a license as of the given time."""
        return LicenseSummary(
            ref_id=installed.ref_id,
            jti=installed.jti,
            holder_kind=installed.holder_kind,
            channel=installed.channel,
            source=installed.source,
            status=installed.status,
            state=installed.access_state_at(right_now),
            seats=installed.seats,
            starts_at=installed.starts_at,
            ends_at=installed.ends_at,
            grace_days=installed.grace_days,
            grace_ends_at=installed.grace_ends_at,
            licensee_name=installed.licensee_name,
            licensee_email=installed.licensee_email,
            installed_time=installed.created_time,
        )
