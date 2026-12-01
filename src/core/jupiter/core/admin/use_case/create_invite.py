"""Invite someone to sign up on this instance, for an admin."""

from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.invite_summary import AdminInviteSummary
from jupiter.core.admin.service.check_seats import CheckSeatsService
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import UserNotFoundError, UserRepository
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AdminCreateInviteArgs(UseCaseArgsBase):
    """Admin create invite args."""

    email_address: EmailAddress
    note: InviteNote | None


@use_case_result
class AdminCreateInviteResult(UseCaseResultBase):
    """Admin create invite result."""

    new_invite: AdminInviteSummary


@mutation_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminCreateInviteUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        AdminCreateInviteArgs, AdminCreateInviteResult
    ]
):
    """Invite someone to sign up on this instance, for an admin.

    The invite is for one email address, which the sign-up has to use, and is
    good for a while. Whoever has the link and the address can sign up. It sits
    under the admin domain of the admin who makes it. It holds a seat of the
    license until it is used, revoked or expires, so it is refused when there
    are none left.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: AdminCreateInviteArgs,
    ) -> AdminCreateInviteResult:
        """Execute the command's action."""
        try:
            existing_user = await uow.get(UserRepository).load_by_email_address(
                args.email_address
            )
        except UserNotFoundError:
            pass
        else:
            if existing_user.archived:
                raise InputValidationError(
                    f"The account of {args.email_address} was closed, and cannot be "
                    "used to sign up again."
                )
            raise InputValidationError(
                f"{args.email_address} already has an account on this instance."
            )

        right_now = context.domain_context.action_timestamp
        for invite in await uow.get_for(Invite).find_all_generic():
            if (
                invite.email_address == args.email_address
                and invite.status_at(right_now) == InviteStatus.PENDING
            ):
                raise InputValidationError(
                    f"{args.email_address} already has a pending invite. "
                    "Revoke it first to make a new one."
                )

        await CheckSeatsService(self._global_properties.hosting).check_can_invite(
            uow, right_now
        )

        admin_domain = await uow.get_for(AdminDomain).load_by_parent(
            context.user.ref_id
        )
        new_invite = await uow.get_for(Invite).create(
            Invite.new_invite(
                context.domain_context,
                admin_domain_ref_id=admin_domain.ref_id,
                email_address=args.email_address,
                note=args.note,
            )
        )
        return AdminCreateInviteResult(
            new_invite=AdminInviteSummary.from_invite(new_invite, right_now)
        )
