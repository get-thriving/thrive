"""Find the invites of this instance, for an admin."""

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_summary import AdminInviteSummary
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AdminFindInvitesArgs(UseCaseArgsBase):
    """Admin find invites args."""


@use_case_result
class AdminFindInvitesResult(UseCaseResultBase):
    """Admin find invites result."""

    invites: list[AdminInviteSummary]


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminFindInvitesUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        AdminFindInvitesArgs, AdminFindInvitesResult
    ]
):
    """Find the invites of this instance, for an admin.

    All of them, the used, expired and revoked ones too, newest first.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminFindInvitesArgs,
    ) -> AdminFindInvitesResult:
        """Execute the command's action."""
        right_now = self._time_provider.get_current_time()
        invites = await uow.get_for(Invite).find_all_generic(allow_archived=True)
        return AdminFindInvitesResult(
            invites=[
                AdminInviteSummary.from_invite(invite, right_now)
                for invite in sorted(
                    invites, key=lambda invite: invite.created_time, reverse=True
                )
            ]
        )
