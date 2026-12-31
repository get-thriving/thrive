"""Make another user of this instance an admin, for an admin."""

from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class PromoteToAdminArgs(UseCaseArgsBase):
    """Promote to admin args."""

    ref_id: EntityId


@mutation_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class PromoteToAdminUseCase(
    JupiterTransactionalLoggedInMutationUseCase[PromoteToAdminArgs, None]
):
    """Make another user of this instance an admin, for an admin.

    There is no way back: an admin can be neither removed nor demoted, and can't
    close their account.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: PromoteToAdminArgs,
    ) -> None:
        """Execute the command's action."""
        # An archived user is not found, like a user that never was.
        user_repository = uow.get_for(User)
        user = await user_repository.load_by_id(args.ref_id)
        if user.role == UserRole.ADMIN:
            raise InputValidationError(f"{user.name} is already an admin.")

        await user_repository.save(user.promote_to_admin(context.domain_context))
