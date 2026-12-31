"""Work out where a user stands with their license."""

from typing import Final

from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.users.category import UserCategory
from jupiter.core.users.root import User
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork, EntityNotFoundError

# When more than one license is in force, the better one counts: paid over the
# initial one, and either over one that is running out its grace period.
_STATE_RANK: Final[dict[AccessState, int]] = {
    AccessState.LICENSED: 2,
    AccessState.TRIAL: 1,
    AccessState.GRACE: 0,
}


class ResolveAccessService:
    """Works out where a user stands with their license, never over the network.

    How it looks is decided by how the deployment is hosted:

    * hosted: the acting user's licenses;
    * self-hosted and local: the instance's licenses, whoever uploaded them.

    There is always one to find, since every user and every instance starts with
    an initial license of 30 days, which gives a `trial`. A license is `licensed`
    until it ends, and then in `grace` for as long as it allows. One that is
    superseded, revoked, not started or past its grace is not in force.

    Of those in force, the best one counts, so a renewal uploaded early, which has
    not started, changes nothing until it does. With none in force the state is
    `read-only`, and it says when the last license ran out. Accounts made for app
    store review are always licensed.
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
                license_ref_id=None,
            )

        licenses = await self._find_licenses(uow, user)
        return self._access_from(licenses, right_now)

    async def do_it_for_instance(
        self, uow: DomainUnitOfWork, right_now: Timestamp
    ) -> Access:
        """Where the instance stands with its licenses, at the time.

        For what is asked of the instance and not of a person, such as the seats
        when someone signs up. It is the instance's licenses whatever the hosting.
        """
        licenses = await uow.get(LicenseRepository).find_all_for_holder(
            LicenseHolderKind.INSTANCE, only_active=True
        )
        return self._access_from(licenses, right_now)

    def _access_from(self, licenses: list[License], right_now: Timestamp) -> Access:
        in_force = [
            (candidate, state)
            for candidate in licenses
            if (state := candidate.access_state_at(right_now)) is not None
        ]
        if len(in_force) > 0:
            # `max` keeps the first of equals, and the licenses are newest first.
            best, state = max(
                in_force,
                key=lambda found: (_STATE_RANK[found[1]], found[0].ends_at),
            )
            return Access(
                state=state,
                ends_at=(
                    best.ends_at
                    if state in (AccessState.LICENSED, AccessState.TRIAL)
                    else best.grace_ends_at
                ),
                seats=best.seats,
                licensee_name=best.licensee_name,
                license_ref_id=best.ref_id,
            )

        started = [
            candidate for candidate in licenses if candidate.starts_at <= right_now
        ]
        if len(started) == 0:
            return Access(
                state=AccessState.READ_ONLY,
                ends_at=None,
                seats=None,
                licensee_name=None,
                license_ref_id=None,
            )
        last = max(started, key=lambda candidate: candidate.grace_ends_at)
        return Access(
            state=AccessState.READ_ONLY,
            ends_at=last.grace_ends_at,
            seats=None,
            licensee_name=None,
            license_ref_id=last.ref_id,
        )

    async def _find_licenses(self, uow: DomainUnitOfWork, user: User) -> list[License]:
        license_repository = uow.get(LicenseRepository)
        if self._hosting == Hosting.HOSTED_GLOBAL:
            try:
                license_domain = await uow.get_for(LicenseDomain).load_by_parent(
                    user.ref_id
                )
            except EntityNotFoundError:
                # Every user gets one when they are created, so this is not meant to
                # happen. This runs on every page, so it must not break them all.
                return []
            return await license_repository.find_all_for_holder(
                LicenseHolderKind.USER, license_domain.ref_id, only_active=True
            )
        return await license_repository.find_all_for_holder(
            LicenseHolderKind.INSTANCE, only_active=True
        )
