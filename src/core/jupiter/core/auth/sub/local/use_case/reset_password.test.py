"""Tests for resetting a forgotten password."""

import pytest
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.auth.sub.local.use_case.reset_password import (
    InvalidResetPasswordCredentialsError,
    ResetPasswordArgs,
    ResetPasswordResult,
    ResetPasswordUseCase,
)
from jupiter.core.auth.testing.builders import new_recovery_token, without_a_password
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import AS_GUEST, DEFAULT_PASSWORD, World

_NEW = "battery-staple-42"


async def _reset(
    world: World,
    token: RecoveryTokenPlain,
    email: EmailAddress | None = None,
    repeat: str = _NEW,
) -> ResetPasswordResult:
    return await world.execute(
        ResetPasswordUseCase,
        ResetPasswordArgs(
            email_address=email or (await world.user()).email_address,
            recovery_token=token,
            new_password=PasswordNewPlain(_NEW),
            new_password_repeat=PasswordNewPlain(repeat),
        ),
        as_user=AS_GUEST,
    )


async def _password_works(world: World, password: str) -> bool:
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)
    return auth.check_password_against(PasswordPlain(password))


async def test_the_recovery_token_sets_a_new_password_once(world: World) -> None:
    """And a new token is handed back for next time."""
    token = await new_recovery_token(world)

    result = await _reset(world, token)

    assert await _password_works(world, _NEW)
    assert not await _password_works(world, DEFAULT_PASSWORD)
    with pytest.raises(InvalidResetPasswordCredentialsError):
        await _reset(world, token)
    await _reset(world, result.new_recovery_token)


async def test_a_wrong_token_or_address_changes_nothing(world: World) -> None:
    """And it doesn't say which of the two was wrong."""
    token = await new_recovery_token(world)

    with pytest.raises(InvalidResetPasswordCredentialsError, match="Username or"):
        await _reset(world, RecoveryTokenPlain.new_recovery_token())
    with pytest.raises(InvalidResetPasswordCredentialsError, match="Username or"):
        await _reset(world, token, email=EmailAddress("nobody@example.com"))

    assert await _password_works(world, DEFAULT_PASSWORD)


async def test_an_account_without_a_password_is_answered_as_a_wrong_token(
    world: World,
) -> None:
    """It has none to reset, which says nothing of how the address signs in."""
    token = await new_recovery_token(world)
    await without_a_password(world)

    with pytest.raises(InvalidResetPasswordCredentialsError, match="Username or"):
        await _reset(world, token)


async def test_the_recorded_mutation_never_holds_the_token(world: World) -> None:
    """Whether the reset worked or not, the event store masks the token."""
    token = await new_recovery_token(world)
    with pytest.raises(InvalidResetPasswordCredentialsError):
        await _reset(world, RecoveryTokenPlain.new_recovery_token())
    await _reset(world, token)

    records, _ = (
        await world.invocation_recorder.find_all_invocation_records_by_context_str(
            "guest", 0, 100
        )
    )
    resets = [record for record in records if record.name == "ResetPasswordUseCase"]
    assert len(resets) == 2
    for record in resets:
        assert record.args["recovery_token"] == "*" * 32
        assert token.token not in str(record.args)
        assert _NEW not in str(record.args)
