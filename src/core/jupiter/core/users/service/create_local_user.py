"""Create a user who signs in with a password."""

from typing import Final

from jupiter.core.admin.domain import AdminDomain
from jupiter.core.auth.service.check_email_not_taken_by_other_method import (
    CheckEmailNotTakenByOtherMethodService,
)
from jupiter.core.auth.sub.email_verification.service.create_email_verification_attempt import (
    CreateEmailVerificationAttemptService,
)
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.backend_blend import JupiterEmailVerificationStrategy
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import JupiterGlobalProperties, JupiterPorts
from jupiter.core.features import UserFeature
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.licensing.service.set_up_user_licensing import (
    SetUpUserLicensingService,
)
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import (
    User,
    UserAlreadyExistsButIsArchivedError,
    UserNotFoundError,
    UserRepository,
)
from jupiter.core.users.sub.web_ui_settings.root import WebUiSettings
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.time_provider import TimeProvider


class CreateLocalUserService:
    """Create a user who signs in with a password.

    What the ways of signing up with a password have in common, which is all of
    it but who is allowed to and what role the user gets. That is for the use
    case to decide, and to check before calling in here.

    Creating is meant to run in the transaction of the use case, and what
    follows the commit, which is sending the email to verify the address, runs
    after it.
    """

    _ports: Final[JupiterPorts]
    _global_properties: Final[JupiterGlobalProperties]
    _time_provider: Final[TimeProvider]

    def __init__(
        self,
        ports: JupiterPorts,
        global_properties: JupiterGlobalProperties,
        time_provider: TimeProvider,
    ) -> None:
        """Constructor."""
        self._ports = ports
        self._global_properties = global_properties
        self._time_provider = time_provider

    async def needs_first_user(self, uow: DomainUnitOfWork) -> bool:
        """Whether this instance is waiting for the user that sets it up.

        Only a self-hosted one is, and a local one as it stands in for it, and
        only until it has a user, archived ones included, so closing the
        first account does not open it again. Hosted has no such user, as
        anyone can sign up. This is the one place that decides it.
        """
        if self._global_properties.hosting.is_hosted_global:
            return False
        return not await uow.get(UserRepository).has_any()

    async def create_in_transaction(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        password: PasswordNewPlain,
        password_repeat: PasswordNewPlain,
    ) -> User:
        """Create the user, and what every user has."""
        (user_feature_flags_controls, _) = infer_feature_flag_controls(
            self._global_properties
        )

        user_feature_flags = {}
        for user_feature in UserFeature:
            user_feature_flags[user_feature] = (
                user_feature_flags_controls.standard_flag_for(user_feature)
            )

        verified_at_creation = (
            self._global_properties.email_verification_strategy
            == JupiterEmailVerificationStrategy.NONE
        )

        try:
            existing_user = await uow.get(UserRepository).load_by_email_address(
                email_address
            )
        except UserNotFoundError:
            pass
        else:
            if existing_user.archived:
                raise UserAlreadyExistsButIsArchivedError(
                    "This account was previously closed and cannot be used to sign in again."
                )
            await CheckEmailNotTakenByOtherMethodService().do_it(uow, email_address)

        new_user = User.new_standard_user_local(
            ctx=ctx,
            role=role,
            email_address=email_address,
            name=name,
            feature_flag_controls=user_feature_flags_controls,
            feature_flags=user_feature_flags,
            verified=verified_at_creation,
        )
        new_user = await uow.get_for(User).create(new_user)

        new_auth = AuthLocal.new_auth(
            ctx,
            user_ref_id=new_user.ref_id,
            password=password,
            password_repeat=password_repeat,
        )
        await uow.get_for(AuthLocal).create(new_auth)

        new_score_log = ScoreLog.new_score_log(ctx=ctx, user_ref_id=new_user.ref_id)
        await uow.get_for(ScoreLog).create(new_score_log)

        new_admin_domain = AdminDomain.new_admin_domain(
            ctx=ctx, user_ref_id=new_user.ref_id
        )
        await uow.get_for(AdminDomain).create(new_admin_domain)

        await SetUpUserLicensingService().do_it(ctx, uow, new_user.ref_id)

        new_machine_access_domain = MachineAccessDomain.new_machine_access_domain(
            ctx=ctx, user_ref_id=new_user.ref_id
        )
        await uow.get_for(MachineAccessDomain).create(new_machine_access_domain)

        new_web_ui_settings = WebUiSettings.new_web_ui_settings(
            ctx=ctx, user_ref_id=new_user.ref_id
        )
        await uow.get_for(WebUiSettings).create(new_web_ui_settings)

        await uow.get_for(NotificationSettings).create(
            NotificationSettings.new_notification_settings(
                ctx=ctx, user_ref_id=new_user.ref_id
            )
        )

        return new_user

    async def finish_after_commit(self, ctx: DomainContext, user: User) -> None:
        """Ask the user to verify their address, if that is called for."""
        if user.verified:
            return
        await CreateEmailVerificationAttemptService(
            self._ports.domain_storage_engine,
            self._ports.email_sender,
            self._global_properties.env,
        ).do_it(
            ctx=ctx,
            right_now=self._time_provider.get_current_time(),
            user_id=user.ref_id,
        )
