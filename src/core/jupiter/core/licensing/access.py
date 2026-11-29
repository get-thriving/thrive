"""Where a user or an instance stands with its license, and what that gives."""

from dataclasses import dataclass

from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.license_seats import LicenseSeats
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.timestamp import Timestamp


@dataclass(frozen=True)
class Access:
    """Where a user or an instance stands with its license.

    A license grants everything, and without one there is a trial and then
    read-only: there are no plans and no limits.
    """

    state: AccessState
    # When the license, its grace period or the trial ends, which for a
    # read-only one is when it ended. None if it never does.
    ends_at: Timestamp | None
    # What the license covers. A trial and a read-only state have none yet.
    seats: LicenseSeats | None
    licensee_name: LicenseeName | None
    # Whether licensing is being enforced yet, which is when it can refuse anything.
    enforced: bool

    @property
    def is_read_only(self) -> bool:
        """Whether there is no license and no trial left."""
        return self.state == AccessState.READ_ONLY

    @property
    def blocks_changes(self) -> bool:
        """Whether changes are refused: read-only, and licensing is enforced."""
        return self.enforced and self.is_read_only
