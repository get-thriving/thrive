"""Refuse what needs a license in force, when there is none."""

from typing import Final

from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.users.root import User
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class RequireLicenseService:
    """Checks that a user can add and change things, which needs a license in force.

    A trial, a license, and a license in its grace period all count. Only when
    none is in force is the account, or the instance, read-only, and then this
    raises `LicenseRequiredError` with a message that says what to do.
    """

    _hosting: Final[Hosting]

    def __init__(self, hosting: Hosting) -> None:
        """Constructor."""
        self._hosting = hosting

    async def do_it(
        self, uow: DomainUnitOfWork, user: User, right_now: Timestamp
    ) -> Access:
        """Return the access of the user, or raise if it is read-only."""
        access = await ResolveAccessService(self._hosting).do_it(uow, user, right_now)
        if access.is_read_only:
            raise LicenseRequiredError(self._message())
        return access

    def _message(self) -> str:
        what_stays = (
            "You can still look at everything, archive and remove things, "
            "and manage your account."
        )
        if self._hosting == Hosting.HOSTED_GLOBAL:
            return (
                "Your license has ended, so your account is read-only. "
                f"{what_stays} Get a new license to add and change things again."
            )
        return (
            "The license of this instance has ended, so it is read-only. "
            f"{what_stays} An admin can upload a new license on the License page "
            "of the admin pages."
        )
