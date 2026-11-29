"""Remove another user of this instance, for an admin."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class AdminRemoveUserArgs(UseCaseArgsBase):
    """Admin remove user args."""

    ref_id: EntityId


@mutation_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminRemoveUserUseCase(
    JupiterTransactionalLoggedInMutationUseCase[AdminRemoveUserArgs, None]
):
    """Remove another user of this instance, for an admin.

    This closes the user's account on their behalf, exactly as if they had
    closed it themselves.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: AdminRemoveUserArgs,
    ) -> None:
        """Execute the command's action."""
        # An archived user is not found, like a user that never was.
        user = await uow.get_for(User).load_by_id(args.ref_id)
        if user.ref_id == context.user.ref_id:
            raise InputValidationError(
                "You cannot remove yourself here. Close your account instead."
            )
        if user.role == UserRole.ADMIN:
            raise InputValidationError("An admin cannot be removed.")

        await CloseUserAccountService(self._ports).archive_in_transaction(
            context.domain_context, uow, user, JupiterArchivalReason.ADMIN
        )

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: AdminRemoveUserArgs,
        result: None,
    ) -> None:
        """Clear provider auth credentials and pictures after the user is archived."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            user = await uow.get_for(User).load_by_id(args.ref_id, allow_archived=True)
            link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user.ref_id)

        await CloseUserAccountService(self._ports).clean_up_after_commit(
            context.domain_context, user, link.workspace_ref_id
        )
