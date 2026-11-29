"""Work out where a user stands with their license."""

from typing import Final

from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.users.category import UserCategory
from jupiter.core.users.root import User
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class ResolveAccessService:
    """Works out where a user stands with their license, never over the network.

    How it looks is decided by how the deployment is hosted:

    * hosted: the acting user's newest active license;
    * self-hosted and local: the instance's newest active license, whoever
      uploaded it.

    There is always one to find, since every user and every instance starts with
    an initial license of 30 days, which gives a `trial`. A license is `licensed`
    until it ends, and then in `grace` for as long as it allows. One that is
    superseded, revoked, not started or past its grace is not in force, and with
    none in force the state is `read-only`. Accounts made for app store review
    are always licensed.
    """

    _hosting: Final[Hosting]

    def __init__(self, hosting: Hosting) -> None:
        """Constructor."""
        self._hosting = hosting

    async def do_it(
        self, uow: DomainUnitOfWork, user: User, right_now: Timestamp
    ) -> Access:
        """Where the user stands with their license, at the time."""
        if user.category == UserCategory.APP_STORE_REVIEW:
            return Access(
                state=AccessState.LICENSED,
                ends_at=None,
                seats=None,
                licensee_name=None,
            )

        newest = await self._find_license(uow, user)
        if newest is None:
            return Access(
                state=AccessState.READ_ONLY,
                ends_at=None,
                seats=None,
                licensee_name=None,
            )
        state = newest.access_state_at(right_now)
        if state is None:
            return Access(
                state=AccessState.READ_ONLY,
                ends_at=newest.grace_ends_at,
                seats=None,
                licensee_name=None,
            )
        return Access(
            state=state,
            ends_at=(
                newest.ends_at
                if state in (AccessState.LICENSED, AccessState.TRIAL)
                else newest.grace_ends_at
            ),
            seats=newest.seats,
            licensee_name=newest.licensee_name,
        )

    async def _find_license(self, uow: DomainUnitOfWork, user: User) -> License | None:
        license_repository = uow.get(LicenseRepository)
        if self._hosting == Hosting.HOSTED_GLOBAL:
            license_domain = await uow.get_for(LicenseDomain).load_by_parent(
                user.ref_id
            )
            return await license_repository.find_newest_active(
                LicenseHolderKind.USER, license_domain.ref_id
            )
        return await license_repository.find_newest_active(LicenseHolderKind.INSTANCE)
