"""Use case for creating a user and their local authentication information."""

from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User
from jupiter.core.users.service.create_local_user import CreateLocalUserService
from jupiter.core.users.service.decide_new_user_role import (
    DecideNewUserRoleService,
)
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.progress_reporter.reporter import (
    ProgressReporter,
)
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitCreateUserLocalArgs(UseCaseArgsBase):
    """Init create user (local auth) use case arguments."""

    user_email_address: EmailAddress
    user_name: UserName
    auth_password: PasswordNewPlain
    auth_password_repeat: PasswordNewPlain


@use_case_result
class InitCreateUserLocalResult(UseCaseResultBase):
    """Init create user (local auth) use case result."""

    new_user: User
    auth_token_ext: AuthTokenExt


@guest_mutation_use_case(exclude_globally=[Hosting.SELF_HOSTED])
@secure_class
class InitCreateUserLocalUseCase(
    JupiterGuestMutationUseCase[InitCreateUserLocalArgs, InitCreateUserLocalResult]
):
    """Use case for creating a user and their local authentication information.

    Anyone can sign up this way, so it is for hosted. A self-hosted instance has
    its first user and then its invites.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: InitCreateUserLocalArgs,
    ) -> InitCreateUserLocalResult:
        """Execute the command's action."""
        service = CreateLocalUserService(
            self._ports,
            self._global_properties,
            self._time_provider,
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            new_user = await service.create_in_transaction(
                context.domain_context,
                uow,
                role=await DecideNewUserRoleService().do_it(uow),
                email_address=args.user_email_address,
                name=args.user_name,
                password=args.auth_password,
                password_repeat=args.auth_password_repeat,
            )

        await service.finish_after_commit(context.domain_context, new_user)

        auth_token = self._auth_token_stamper.stamp_for_general_long(new_user.ref_id)

        return InitCreateUserLocalResult(
            new_user=new_user,
            auth_token_ext=auth_token.to_ext(),
        )
