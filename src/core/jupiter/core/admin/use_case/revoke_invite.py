"""Take back an invite of this instance, for an admin."""

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class AdminRevokeInviteArgs(UseCaseArgsBase):
    """Admin revoke invite args."""

    ref_id: EntityId


@mutation_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminRevokeInviteUseCase(
    JupiterTransactionalLoggedInMutationUseCase[AdminRevokeInviteArgs, None]
):
    """Take back an invite of this instance, for an admin.

    Only an invite that can still be used is worth taking back. Revoking it
    archives it, and the link stops working.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: AdminRevokeInviteArgs,
    ) -> None:
        """Execute the command's action."""
        invite = await uow.get_for(Invite).load_by_id(args.ref_id, allow_archived=True)
        status = invite.status_at(context.domain_context.action_timestamp)
        if status != InviteStatus.PENDING:
            raise InputValidationError(
                f"Only a pending invite can be revoked, and this one is {status.value}."
            )

        invite = invite.mark_archived(
            context.domain_context, JupiterArchivalReason.ADMIN
        )
        await uow.get_for(Invite).save(invite)
