"""Use case for creating the first user of a self-hosted instance."""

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
class InitCreateFirstUserArgs(UseCaseArgsBase):
    """Init create first user use case arguments."""

    user_email_address: EmailAddress
    user_name: UserName
    auth_password: PasswordNewPlain
    auth_password_repeat: PasswordNewPlain


@use_case_result
class InitCreateFirstUserResult(UseCaseResultBase):
    """Init create first user use case result."""

    new_user: User
    auth_token_ext: AuthTokenExt


@guest_mutation_use_case(exclude_globally=[Hosting.HOSTED_GLOBAL])
@secure_class
class InitCreateFirstUserUseCase(
    JupiterGuestMutationUseCase[InitCreateFirstUserArgs, InitCreateFirstUserResult]
):
    """Use case for creating the first user of a self-hosted instance.

    Whoever gets here first sets the instance up, and is its admin. Once it has
    a user, archived ones included, this is closed for good, and people join
    through an invite from an admin.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: InitCreateFirstUserArgs,
    ) -> InitCreateFirstUserResult:
        """Execute the command's action."""
        service = CreateLocalUserService(
            self._ports,
            self._global_properties,
            self._time_provider,
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            if not await service.needs_first_user(uow):
                raise InputValidationError(
                    "This instance already has its first user. "
                    "Ask an admin of the instance for an invite."
                )
            new_user = await service.create_in_transaction(
                context.domain_context,
                uow,
                role=UserRole.ADMIN,
                email_address=args.user_email_address,
                name=args.user_name,
                password=args.auth_password,
                password_repeat=args.auth_password_repeat,
            )

        await service.finish_after_commit(context.domain_context, new_user)

        auth_token = self._auth_token_stamper.stamp_for_general_long(new_user.ref_id)

        return InitCreateFirstUserResult(
            new_user=new_user,
            auth_token_ext=auth_token.to_ext(),
        )
