"""Tests for asking for a new email verification code."""

import pytest
from jupiter.core.auth.sub.email_verification.root import EmailVerificationAttempt
from jupiter.core.auth.sub.email_verification.use_case.create import (
    CreateEmailVerificationAttemptArgs,
    CreateEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.testing.builders import (
    last_code_sent,
    unverified_user,
    verifying_properties,
)
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.core.users.root import UserEmailAlreadyVerifiedError
from jupiter.framework.auth.auth_token import InvalidAuthTokenError


async def test_a_new_code_is_emailed_to_the_user_signed_in(
    make_world: MakeWorld,
) -> None:
    """With the session signing up gave them: they have no workspace yet."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)
        carol = await unverified_user(world, "carol@example.com")
        world.time.advance(minutes=1)

        await world.execute(
            CreateEmailVerificationAttemptUseCase,
            CreateEmailVerificationAttemptArgs(),
            as_user=bob,
        )

        async with world.uow() as uow:
            bobs = await uow.get_for(EmailVerificationAttempt).find_all(
                parent_ref_id=bob
            )
            carols = await uow.get_for(EmailVerificationAttempt).find_all(
                parent_ref_id=carol
            )
        assert (len(bobs), len(carols)) == (2, 1)
        newest = max(bobs, key=lambda a: a.created_time)
        assert newest.code.check_against(last_code_sent(world))


async def test_without_a_session_there_is_no_one_to_send_to(
    make_world: MakeWorld,
) -> None:
    """Nobody can have codes sent to whoever they name."""
    async with make_world(global_properties=verifying_properties()) as world:
        await unverified_user(world)

        with pytest.raises(InvalidAuthTokenError):
            await world.execute(
                CreateEmailVerificationAttemptUseCase,
                CreateEmailVerificationAttemptArgs(),
                as_user=AS_GUEST,
            )

        assert len(world.email_sender.verification_emails) == 1


async def test_a_verified_user_gets_no_code(world: World) -> None:
    """There is nothing left to verify."""
    with pytest.raises(UserEmailAlreadyVerifiedError):
        await world.execute(
            CreateEmailVerificationAttemptUseCase,
            CreateEmailVerificationAttemptArgs(),
        )
