"""Tests for signing up with an email address and a password."""

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.application.use_case.init_create_user_local import (
    InitCreateUserLocalArgs,
    InitCreateUserLocalUseCase,
)
from jupiter.core.auth.service.check_email_not_taken_by_other_method import (
    AccountExistsWithOtherAuthMethodError,
)
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.hosting import Hosting
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import AS_GUEST, DEFAULT_PASSWORD, World
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.sub.web_ui_settings.root import WebUiSettings
from jupiter.framework.errors import InputValidationError


def _args(
    email: str = "bob@example.com",
    password: str = DEFAULT_PASSWORD,
    repeat: str | None = None,
) -> InitCreateUserLocalArgs:
    return InitCreateUserLocalArgs(
        user_email_address=EmailAddress(email),
        user_name=UserName("Bob"),
        auth_password=PasswordNewPlain.from_raw(password),
        auth_password_repeat=PasswordNewPlain.from_raw(repeat or password),
    )


async def test_a_new_user_is_made_and_signed_in(world: World) -> None:
    """With all a user hangs off them, and a token for themselves."""
    result = await world.execute(InitCreateUserLocalUseCase, _args(), as_user=AS_GUEST)

    user = result.new_user
    assert user.email_address == EmailAddress("bob@example.com")
    assert user.name == UserName("Bob")
    assert user.role == UserRole.STANDARD
    assert world.verify_auth_token(result.auth_token_ext).user_ref_id == user.ref_id
    async with world.uow() as uow:
        assert await uow.get_for(User).load_by_id(user.ref_id) == user
        for kind in (
            AuthLocal,
            ScoreLog,
            AdminDomain,
            MachineAccessDomain,
            WebUiSettings,
            NotificationSettings,
        ):
            assert (await uow.get_for(kind).load_by_parent(user.ref_id)) is not None


async def test_an_address_already_signed_up_is_refused(world: World) -> None:
    """The world's user has it, and is told how they sign in."""
    ada = await world.user()

    with pytest.raises(AccountExistsWithOtherAuthMethodError, match="password"):
        await world.execute(
            InitCreateUserLocalUseCase,
            _args(str(ada.email_address)),
            as_user=AS_GUEST,
        )


async def test_the_passwords_have_to_match(world: World) -> None:
    """The second is to catch a typo in the first."""
    with pytest.raises(InputValidationError):
        await world.execute(
            InitCreateUserLocalUseCase,
            _args(repeat="a-Different-password-2"),
            as_user=AS_GUEST,
        )


def test_is_not_offered_on_a_self_hosted_instance() -> None:
    """There the first user signs up, and then the invited ones."""
    assert InitCreateUserLocalUseCase.get_excluded_globally() == [Hosting.SELF_HOSTED]
    assert not make_global_properties(hosting=Hosting.SELF_HOSTED).allows(
        None, InitCreateUserLocalUseCase.get_excluded_globally()
    )
