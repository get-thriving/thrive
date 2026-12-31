"""Use case for creating a user from an invite, on a self-hosted instance."""

from jupiter.core.admin.invite import Invite, InviteRepository
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.admin.service.check_seats import CheckSeatsService
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.service.create_local_user import CreateLocalUserService
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitCreateUserInviteArgs(UseCaseArgsBase):
    """Init create user from an invite use case arguments."""

    invite_external_id: InviteExternalId
    user_email_address: EmailAddress
    user_name: UserName
    auth_password: PasswordNewPlain
    auth_password_repeat: PasswordNewPlain


@use_case_result
class InitCreateUserInviteResult(UseCaseResultBase):
    """Init create user from an invite use case result."""

    new_user: User
    auth_token_ext: AuthTokenExt


@guest_mutation_use_case(exclude_globally=[Hosting.HOSTED_GLOBAL])
@secure_class
class InitCreateUserInviteUseCase(
    JupiterGuestMutationUseCase[InitCreateUserInviteArgs, InitCreateUserInviteResult]
):
    """Use case for creating a user from an invite, on a self-hosted instance.

    The invite has to be pending, and the user has to sign up with the address
    it is for, and the license has to have a seat for them. It is used up in the
    same transaction that creates the user.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: InitCreateUserInviteArgs,
    ) -> InitCreateUserInviteResult:
        """Execute the command's action."""
        service = CreateLocalUserService(
            self._ports,
            self._global_properties,
            self._time_provider,
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            invite = await uow.get(InviteRepository).load_by_external_id(
                args.invite_external_id, allow_archived=True
            )
            invite.check_can_be_used(context.domain_context.action_timestamp)
            if invite.email_address != args.user_email_address:
                raise InputValidationError(
                    "This invite is for a different email address."
                )

            # The invite holds a seat already, so this only fails if the license
            # shrank, or ran out, since it was made.
            await CheckSeatsService(
                self._global_properties.hosting
            ).check_can_sign_up_from_invite(
                uow, context.domain_context.action_timestamp
            )

            new_user = await service.create_in_transaction(
                context.domain_context,
                uow,
                role=UserRole.STANDARD,
                email_address=args.user_email_address,
                name=args.user_name,
                password=args.auth_password,
                password_repeat=args.auth_password_repeat,
            )
            await uow.get_for(Invite).save(
                invite.mark_used(context.domain_context, new_user.ref_id)
            )

        await service.finish_after_commit(context.domain_context, new_user)

        auth_token = self._auth_token_stamper.stamp_for_general_long(new_user.ref_id)

        return InitCreateUserInviteResult(
            new_user=new_user,
            auth_token_ext=auth_token.to_ext(),
        )
