"""Load an invite for the page where it is taken up."""

from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite import InviteRepository
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGuestReadonlyContext,
    JupiterGuestReadonlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User
from jupiter.framework.use_case import guest_readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitLoadUserInviteArgs(UseCaseArgsBase):
    """Init load user invite use case arguments."""

    invite_external_id: InviteExternalId


@use_case_result
class InitLoadUserInviteResult(UseCaseResultBase):
    """Init load user invite use case result."""

    status: InviteStatus
    email_address: EmailAddress
    invited_by_name: UserName
    invited_by_email_address: EmailAddress
    note: InviteNote | None


@guest_readonly_use_case(exclude_globally=[Hosting.HOSTED_GLOBAL])
class InitLoadUserInviteUseCase(
    JupiterGuestReadonlyUseCase[InitLoadUserInviteArgs, InitLoadUserInviteResult]
):
    """Load an invite for the page where it is taken up.

    For someone who isn't signed in yet, so it gives what the page needs and the
    link already says: who the invite is for, who sent it, the note they left
    with it, and whether it can still be used. An invite that doesn't exist is not found.
    """

    async def _execute(
        self,
        context: JupiterGuestReadonlyContext,
        args: InitLoadUserInviteArgs,
    ) -> InitLoadUserInviteResult:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            invite = await uow.get(InviteRepository).load_by_external_id(
                args.invite_external_id, allow_archived=True
            )
            admin_domain = await uow.get_for(AdminDomain).load_by_id(
                invite.admin_domain.ref_id, allow_archived=True
            )
            invited_by = await uow.get_for(User).load_by_id(
                admin_domain.user.ref_id, allow_archived=True
            )

        return InitLoadUserInviteResult(
            status=invite.status_at(self._time_provider.get_current_time()),
            email_address=invite.email_address,
            invited_by_name=invited_by.name,
            invited_by_email_address=invited_by.email_address,
            note=invite.note,
        )
