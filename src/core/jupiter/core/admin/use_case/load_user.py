"""Load one user of this instance, for an admin."""

from jupiter.core.admin.user_details import AdminUserDetails
from jupiter.core.auth.service.load_linked_auth_methods import (
    LoadLinkedAuthMethodsService,
)
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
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
class AdminLoadUserArgs(UseCaseArgsBase):
    """Admin load user args."""

    ref_id: EntityId


@use_case_result
class AdminLoadUserResult(UseCaseResultBase):
    """Admin load user result."""

    user: AdminUserDetails


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminLoadUserUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[AdminLoadUserArgs, AdminLoadUserResult]
):
    """Load one user of this instance, for an admin."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminLoadUserArgs,
    ) -> AdminLoadUserResult:
        """Execute the command's action."""
        # An archived user is not found, like a user that never was.
        user = await uow.get_for(User).load_by_id(args.ref_id)
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user.ref_id)
        workspace = await uow.get_for(Workspace).load_by_id(
            link.workspace_ref_id, allow_archived=True
        )
        linked_auth_methods = await LoadLinkedAuthMethodsService().do_it(
            uow, user.ref_id
        )
        return AdminLoadUserResult(
            user=AdminUserDetails.from_user(user, linked_auth_methods, workspace.name)
        )
