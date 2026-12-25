"""Tests for signing in with an email address and a password."""

import pytest
from jupiter.core.application.use_case.login_local import (
    InvalidLoginCredentialsError,
    InvalidLoginMethodError,
    LoginLocalArgs,
    LoginLocalUseCase,
)
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.testing.builders import without_a_password
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import AS_GUEST, DEFAULT_PASSWORD, World


def _args(email: str, password: str = DEFAULT_PASSWORD) -> LoginLocalArgs:
    return LoginLocalArgs(
        email_address=EmailAddress(email), password=PasswordPlain(password)
    )


async def test_the_right_password_signs_the_user_in(world: World) -> None:
    """With a token for them."""
    ada = await world.user()

    result = await world.execute(
        LoginLocalUseCase, _args(str(ada.email_address)), as_user=AS_GUEST
    )

    assert world.verify_auth_token(result.auth_token_ext).user_ref_id == ada.ref_id


async def test_a_wrong_password_is_refused(world: World) -> None:
    """Without saying which of the two was wrong."""
    ada = await world.user()

    with pytest.raises(InvalidLoginCredentialsError, match="email or password"):
        await world.execute(
            LoginLocalUseCase,
            _args(str(ada.email_address), "a-Wrong-password-9"),
            as_user=AS_GUEST,
        )


async def test_an_unknown_address_is_refused_the_same_way(world: World) -> None:
    """So no one learns who has an account."""
    with pytest.raises(InvalidLoginCredentialsError, match="email or password"):
        await world.execute(
            LoginLocalUseCase, _args("nobody@example.com"), as_user=AS_GUEST
        )


async def test_an_account_without_a_password_is_told_how_to_sign_in(
    world: World,
) -> None:
    """It signs in with Google or Apple."""
    ada = await world.user()
    await without_a_password(world)

    with pytest.raises(InvalidLoginMethodError, match="does not use a password"):
        await world.execute(
            LoginLocalUseCase, _args(str(ada.email_address)), as_user=AS_GUEST
        )
