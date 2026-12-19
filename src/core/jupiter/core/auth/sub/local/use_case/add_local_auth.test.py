"""Tests for adding a password to an account."""

import pytest
from jupiter.core.auth.service.auth_link_errors import AuthMethodAlreadyLinkedError
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.auth.sub.local.use_case.add_local_auth import (
    AddLocalAuthArgs,
    AddLocalAuthUseCase,
)
from jupiter.core.auth.testing.builders import (
    mark_verified,
    stored_as_unverified,
    without_a_password,
)
from jupiter.core.backend_blend import JupiterEmailVerificationStrategy
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError

_PASSWORD = "battery-staple-42"  # nosec B105 - made up for the test


def _args(repeat: str = _PASSWORD) -> AddLocalAuthArgs:
    return AddLocalAuthArgs(
        new_password=PasswordNewPlain(_PASSWORD),
        new_password_repeat=PasswordNewPlain(repeat),
    )


async def test_an_account_without_a_password_gets_one(world: World) -> None:
    """With a recovery token, shown once."""
    await without_a_password(world)

    result = await world.execute(AddLocalAuthUseCase, _args())

    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)
        token = await uow.get_for(RecoveryToken).load_by_parent(auth.ref_id)
    assert auth.check_password_against(PasswordPlain(_PASSWORD))
    assert token.check_recovery_token(result.new_recovery_token)


async def test_the_email_address_must_be_verified_first(
    make_world: MakeWorld,
) -> None:
    """Password sign-in is by email address, so it must be the user's."""
    properties = make_global_properties(
        email_verification_strategy=JupiterEmailVerificationStrategy.VERIFY
    )
    async with make_world(global_properties=properties) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await without_a_password(world, bob, verified=False)
        await stored_as_unverified(world, bob)

        with pytest.raises(InputValidationError, match="Verify"):
            await world.execute(AddLocalAuthUseCase, _args(), as_user=bob)


async def test_an_account_that_has_a_password_keeps_it(world: World) -> None:
    """Changing it is another use case, which asks for the current one."""
    await mark_verified(world)

    with pytest.raises(AuthMethodAlreadyLinkedError):
        await world.execute(AddLocalAuthUseCase, _args())


async def test_the_password_and_its_repeat_must_match(world: World) -> None:
    """Nothing is added otherwise."""
    await without_a_password(world)

    with pytest.raises(InputValidationError, match="match"):
        await world.execute(AddLocalAuthUseCase, _args(repeat="battery-staple-43"))

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)
