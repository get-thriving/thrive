"""Where a user or an instance stands with its license, and what that gives."""

from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class Access(CompositeValue):
    """Where a user or an instance stands with its license.

    A license grants everything, and the one everybody starts with lasts 30 days:
    there are no plans and no limits.
    """

    state: AccessState
    # When the license, or its grace period, ends. For a read-only state it is
    # when the last one did, if there ever was one. None if it never ends.
    ends_at: Timestamp | None
    # What the license covers.
    seats: LicenseSeats | None
    licensee_name: LicenseeName | None
    # The license this comes from: the one in force or, if none is, the last one that
    # ran out. None if there never was one, and for accounts made for app store review.
    license_ref_id: EntityId | None

    @property
    def is_read_only(self) -> bool:
        """Whether there is no license in force."""
        return self.state == AccessState.READ_ONLY
