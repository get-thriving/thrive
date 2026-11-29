"""Find the users of this instance, for an admin."""

from jupiter.core.admin.user_summary import AdminUserSummary
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AdminFindUsersArgs(UseCaseArgsBase):
    """Admin find users args."""


@use_case_result
class AdminFindUsersResult(UseCaseResultBase):
    """Admin find users result."""

    users: list[AdminUserSummary]


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminFindUsersUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        AdminFindUsersArgs, AdminFindUsersResult
    ]
):
    """Find the users of this instance, for an admin."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminFindUsersArgs,
    ) -> AdminFindUsersResult:
        """Execute the command's action."""
        users = await uow.get_for(User).find_all()
        return AdminFindUsersResult(
            users=[
                AdminUserSummary.from_user(user)
                for user in sorted(users, key=lambda user: str(user.name).lower())
            ]
        )
