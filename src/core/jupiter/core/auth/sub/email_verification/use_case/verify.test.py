"""Tests for verifying an email address with the code sent to it."""

import pytest
from jupiter.core.auth.sub.email_verification.root import (
    EXPIRES_IN_MINS,
    MAX_RETRIES,
    NoActiveEmailVerificationAttemptError,
)
from jupiter.core.auth.sub.email_verification.use_case.create import (
    CreateEmailVerificationAttemptArgs,
    CreateEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.sub.email_verification.use_case.verify import (
    VerifyEmailVerificationAttemptArgs,
    VerifyEmailVerificationAttemptResult,
    VerifyEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.auth.testing.builders import (
    last_code_sent,
    unverified_user,
    verifying_properties,
)
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.core.users.root import User, UserEmailAlreadyVerifiedError
from jupiter.framework.auth.auth_token import InvalidAuthTokenError
from jupiter.framework.base.entity_id import EntityId


async def _verify(
    world: World, user_ref_id: EntityId, code: VerificationCodePlain
) -> VerifyEmailVerificationAttemptResult:
    return await world.execute(
        VerifyEmailVerificationAttemptUseCase,
        VerifyEmailVerificationAttemptArgs(code=code),
        as_user=user_ref_id,
    )


def _wrong(code: VerificationCodePlain) -> VerificationCodePlain:
    return VerificationCodePlain("000000" if code.code_raw != "000000" else "111111")


async def _is_verified(world: World, user_ref_id: EntityId) -> bool:
    async with world.uow() as uow:
        return (await uow.get_for(User).load_by_id(user_ref_id)).verified


async def test_the_code_sent_verifies_the_user(make_world: MakeWorld) -> None:
    """And there is nothing to retry."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        result = await _verify(world, bob, last_code_sent(world))

        assert (result.verified, result.can_retry) == (True, False)
        assert await _is_verified(world, bob)
        with pytest.raises(UserEmailAlreadyVerifiedError):
            await _verify(world, bob, last_code_sent(world))


async def test_a_wrong_code_counts_until_the_tries_run_out(
    make_world: MakeWorld,
) -> None:
    """Then the user can ask for a new code, and the old attempt takes no more."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)
        code = last_code_sent(world)

        for _ in range(MAX_RETRIES - 1):
            result = await _verify(world, bob, _wrong(code))
            assert (result.verified, result.can_retry) == (False, False)
        last = await _verify(world, bob, _wrong(code))

        assert (last.verified, last.can_retry) == (False, True)
        with pytest.raises(NoActiveEmailVerificationAttemptError):
            await _verify(world, bob, code)
        assert not await _is_verified(world, bob)


async def test_an_expired_code_verifies_nothing(make_world: MakeWorld) -> None:
    """The user asks for a new one."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)
        world.time.advance(minutes=EXPIRES_IN_MINS)

        with pytest.raises(NoActiveEmailVerificationAttemptError):
            await _verify(world, bob, last_code_sent(world))


async def test_the_newest_code_is_the_one_checked(make_world: MakeWorld) -> None:
    """Asking for a new code moves on from the old one."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)
        world.time.advance(minutes=1)
        await world.execute(
            CreateEmailVerificationAttemptUseCase,
            CreateEmailVerificationAttemptArgs(),
            as_user=bob,
        )

        result = await _verify(world, bob, last_code_sent(world))

        assert result.verified


async def test_a_code_verifies_only_the_user_signed_in(
    make_world: MakeWorld,
) -> None:
    """Carol's session can't use Bob's code: it checks Carol's attempts."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)
        carol = await unverified_user(world, "carol@example.com")

        result = await _verify(world, carol, last_code_sent(world, "bob@example.com"))

        assert not result.verified
        assert not await _is_verified(world, bob)


async def test_without_a_session_nothing_is_verified(make_world: MakeWorld) -> None:
    """Nobody can try codes for whoever they name."""
    async with make_world(global_properties=verifying_properties()) as world:
        await unverified_user(world)

        with pytest.raises(InvalidAuthTokenError):
            await world.execute(
                VerifyEmailVerificationAttemptUseCase,
                VerifyEmailVerificationAttemptArgs(code=last_code_sent(world)),
                as_user=AS_GUEST,
            )
