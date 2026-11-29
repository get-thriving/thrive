"""Working out where a user stands with their license."""

from typing import Final

from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.trial import trial_ends_at
from jupiter.core.users.category import UserCategory
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class AccessResolver:
    """Works out where a user stands with their license, never over the network.

    How it looks is decided by how the deployment is hosted:

    * hosted: the acting user's newest active license, then their trial, which
      started when they signed up;
    * self-hosted and local: the instance's newest active license, whoever
      uploaded it, then the instance's trial, which started when its first user
      did, archived ones included.

    A license is `licensed` until it ends, and then in `grace` for as long as it
    allows. A license that is superseded, revoked, not started or past its grace
    is not in force, and the trial decides. Accounts made for app store review
    are always licensed.
    """

    _hosting: Final[Hosting]
    _licensing_enforced_from: Final[ADate | None]

    def __init__(self, hosting: Hosting, licensing_enforced_from: ADate | None) -> None:
        """Constructor."""
        self._hosting = hosting
        self._licensing_enforced_from = licensing_enforced_from

    async def resolve(
        self, uow: DomainUnitOfWork, user: User, right_now: Timestamp
    ) -> Access:
        """Where the user stands with their license, at the time."""
        enforced = self._is_enforced(right_now)

        if user.category == UserCategory.APP_STORE_REVIEW:
            return Access(
                state=AccessState.LICENSED,
                ends_at=None,
                seats=None,
                licensee_name=None,
                enforced=enforced,
            )

        license_in_force = await self._find_license(uow, user)
        if license_in_force is not None:
            state = license_in_force.access_state_at(right_now)
            if state is not None:
                return Access(
                    state=state,
                    ends_at=(
                        license_in_force.ends_at
                        if state == AccessState.LICENSED
                        else license_in_force.grace_ends_at
                    ),
                    seats=license_in_force.seats,
                    licensee_name=license_in_force.licensee_name,
                    enforced=enforced,
                )

        trial_ends = trial_ends_at(
            await self._trial_started_at(uow, user), self._licensing_enforced_from
        )
        return Access(
            state=(
                AccessState.TRIAL if right_now < trial_ends else AccessState.READ_ONLY
            ),
            ends_at=trial_ends,
            seats=None,
            licensee_name=None,
            enforced=enforced,
        )

    def _is_enforced(self, right_now: Timestamp) -> bool:
        if self._licensing_enforced_from is None:
            return False
        enforced_at = self._licensing_enforced_from.to_timestamp_at_start_of_day()
        return not right_now < enforced_at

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

    async def _trial_started_at(self, uow: DomainUnitOfWork, user: User) -> Timestamp:
        if self._hosting == Hosting.HOSTED_GLOBAL:
            return user.created_time
        first_created_time = await uow.get(UserRepository).find_first_created_time()
        return user.created_time if first_created_time is None else first_created_time
