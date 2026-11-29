"""Close an account and workspace."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.users.role import UserRole
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class CloseAccountArgs(UseCaseArgsBase):
    """Close account args."""


@secure_class
@mutation_use_case()
class CloseAccountUseCase(
    JupiterTransactionalLoggedInMutationUseCase[CloseAccountArgs, None]
):
    """Close account use case."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CloseAccountArgs,
    ) -> None:
        """Execute the command's action."""
        # On hosted, roles grant nothing, so an admin there is a user like any.
        if (
            not self._global_properties.hosting.is_hosted_global
            and context.user.role == UserRole.ADMIN
        ):
            raise InputValidationError(
                "An admin cannot close their account, as the instance would be "
                "left without one."
            )

        await CloseUserAccountService(self._ports).archive_in_transaction(
            context.domain_context, uow, context.user, JupiterArchivalReason.USER
        )

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CloseAccountArgs,
        result: None,
    ) -> None:
        """Clear provider auth credentials and pictures after the account is archived."""
        await CloseUserAccountService(self._ports).clean_up_after_commit(
            context.domain_context, context.user, context.workspace.ref_id
        )
