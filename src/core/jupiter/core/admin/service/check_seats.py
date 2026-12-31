"""Check that an instance has seats left for another user."""

from typing import Final

from jupiter.core.admin.service.count_seats_used import CountSeatsUsedService
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import DomainUnitOfWork


class CheckSeatsService:
    """Checks that the license of an instance has a seat for one more user.

    A seat is taken by a user who is not archived and by an invite that is still
    pending (`CountSeatsUsedService`). So an invite takes a seat when it is made,
    and the user who signs up from it takes over that same seat. The first user
    of an instance doesn't come through here: they are always allowed.

    Seats never remove or lock out anyone who is already there. They are only
    checked when someone is about to be let in.
    """

    _hosting: Final[Hosting]

    def __init__(self, hosting: Hosting) -> None:
        """Constructor."""
        self._hosting = hosting

    async def check_can_invite(
        self, uow: DomainUnitOfWork, right_now: Timestamp
    ) -> None:
        """Raise unless there is a free seat to hold for a new invite."""
        await self._check(uow, right_now, taken_by_this=1)

    async def check_can_sign_up_from_invite(
        self, uow: DomainUnitOfWork, right_now: Timestamp
    ) -> None:
        """Raise unless the invite being used still fits the license.

        The invite already holds its seat, so this only fails if the license
        shrank, or ran out, since the invite was made.
        """
        await self._check(uow, right_now, taken_by_this=0)

    async def _check(
        self, uow: DomainUnitOfWork, right_now: Timestamp, taken_by_this: int
    ) -> None:
        access = await ResolveAccessService(self._hosting).do_it_for_instance(
            uow, right_now
        )
        if access.is_read_only:
            raise LicenseRequiredError(
                "The license of this instance has ended, so there are no seats to "
                "give. Upload a new license first."
            )
        # Only an instance that is read only has no license to give seats.
        assert access.seats is not None
        used = await CountSeatsUsedService().do_it(uow, right_now)
        if used + taken_by_this > access.seats.the_seats:
            raise InputValidationError(
                f"All {access.seats} seats of the license are taken, by users and "
                "by pending invites. Revoke an invite, or upload a license with "
                "more seats."
            )
