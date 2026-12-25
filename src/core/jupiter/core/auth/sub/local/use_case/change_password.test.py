"""Tests for changing a password."""

import pytest
from jupiter.core.application.use_case.login_local import InvalidLoginMethodError
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.use_case.change_password import (
    ChangePasswordArgs,
    ChangePasswordUseCase,
    InvalidChangePasswordCredentialsError,
)
from jupiter.core.auth.testing.builders import without_a_password
from jupiter.core.testing.world import DEFAULT_PASSWORD, World

_NEW = "battery-staple-42"


def _args(current: str) -> ChangePasswordArgs:
    return ChangePasswordArgs(
        current_password=PasswordPlain(current),
        new_password=PasswordNewPlain(_NEW),
        new_password_repeat=PasswordNewPlain(_NEW),
    )


async def _password_works(world: World, password: str) -> bool:
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)
    return auth.check_password_against(PasswordPlain(password))


async def test_the_new_password_takes_the_place_of_the_old(world: World) -> None:
    """Given the current one."""
    await world.execute(ChangePasswordUseCase, _args(DEFAULT_PASSWORD))

    assert await _password_works(world, _NEW)
    assert not await _password_works(world, DEFAULT_PASSWORD)


async def test_a_wrong_current_password_changes_nothing(world: World) -> None:
    """Someone at an unlocked computer can't take the account."""
    with pytest.raises(InvalidChangePasswordCredentialsError):
        await world.execute(ChangePasswordUseCase, _args("not-the-password"))

    assert await _password_works(world, DEFAULT_PASSWORD)


async def test_an_account_without_a_password_has_none_to_change(world: World) -> None:
    """It signs in another way."""
    await without_a_password(world)

    with pytest.raises(InvalidLoginMethodError):
        await world.execute(ChangePasswordUseCase, _args(DEFAULT_PASSWORD))
