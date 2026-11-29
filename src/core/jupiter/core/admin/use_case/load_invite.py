"""Load an invite of this instance, for an admin."""

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_summary import AdminInviteSummary
from jupiter.core.common.url_path import UrlPath
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AdminLoadInviteArgs(UseCaseArgsBase):
    """Admin load invite args."""

    ref_id: EntityId


@use_case_result
class AdminLoadInviteResult(UseCaseResultBase):
    """Admin load invite result."""

    invite: AdminInviteSummary
    # The page of the web UI where the invite is taken up. The link to send is
    # that path on the web UI's address, with the invite's id as its `invite`
    # query parameter.
    invite_path: UrlPath


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminLoadInviteUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        AdminLoadInviteArgs, AdminLoadInviteResult
    ]
):
    """Load an invite of this instance, for an admin.

    The WebAPI does not know where the web UI is, so the link is the web UI's to
    put together from the path.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminLoadInviteArgs,
    ) -> AdminLoadInviteResult:
        """Execute the command's action."""
        invite = await uow.get_for(Invite).load_by_id(args.ref_id, allow_archived=True)
        return AdminLoadInviteResult(
            invite=AdminInviteSummary.from_invite(
                invite, self._time_provider.get_current_time()
            ),
            invite_path=self._global_properties.webui_invite_path,
        )
