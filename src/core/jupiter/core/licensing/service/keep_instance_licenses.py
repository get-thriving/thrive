"""Keep the licenses of the instance when the user they are kept with goes."""

from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork, EntityNotFoundError


class KeepInstanceLicensesService:
    """Move the instance's licenses from a user who is going to one who stays.

    The licenses of an instance sit under the license domain of a user: the
    first one, for the license it starts with, and an admin, for one they
    uploaded. When that user is removed for good, as an abandoned sign-up is,
    the licenses would go with them, and everyone else would be read-only. So
    they go to the user who stays the longest: the first admin left, or the
    first user left when there is no admin. With nobody left there is no one to
    give them to, and the next sign-up starts the instance afresh.

    Meant to run in the transaction that removes the user, before it does.
    """

    async def do_it(
        self, ctx: DomainContext, uow: DomainUnitOfWork, leaving_user_ref_id: EntityId
    ) -> None:
        """Move the instance's licenses away from the leaving user, if they hold any."""
        try:
            leaving_domain = await uow.get_for(LicenseDomain).load_by_parent(
                leaving_user_ref_id
            )
        except EntityNotFoundError:
            return
        licenses = await uow.get(LicenseRepository).find_all_for_holder(
            LicenseHolderKind.INSTANCE, leaving_domain.ref_id
        )
        if not licenses:
            return

        staying = [
            user
            for user in await uow.get_for(User).find_all()
            if user.ref_id != leaving_user_ref_id
        ]
        if not staying:
            return
        heir = min(
            staying,
            key=lambda user: (user.role != UserRole.ADMIN, user.ref_id.as_int()),
        )
        heir_domain = await uow.get_for(LicenseDomain).load_by_parent(heir.ref_id)
        for license_ in licenses:
            await uow.get_for(License).save(license_.move_to(ctx, heir_domain.ref_id))
