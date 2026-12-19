"""Tests for asking for a new email verification code."""

import pytest
from jupiter.core.auth.sub.email_verification.root import EmailVerificationAttempt
from jupiter.core.auth.sub.email_verification.use_case.create import (
    CreateEmailVerificationAttemptArgs,
    CreateEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.testing.builders import unverified_user, verifying_properties
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.core.users.root import UserEmailAlreadyVerifiedError


async def test_a_new_code_is_emailed(make_world: MakeWorld) -> None:
    """Without being logged in: an unverified user can't log in yet."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        await world.execute(
            CreateEmailVerificationAttemptUseCase,
            CreateEmailVerificationAttemptArgs(user_id=bob),
            as_user=AS_GUEST,
        )

        async with world.uow() as uow:
            attempts = await uow.get_for(EmailVerificationAttempt).find_all(
                parent_ref_id=bob
            )
        assert len(attempts) == 2
        assert len(world.email_sender.verification_emails) == 2


async def test_a_verified_user_gets_no_code(world: World) -> None:
    """There is nothing left to verify."""
    with pytest.raises(UserEmailAlreadyVerifiedError):
        await world.execute(
            CreateEmailVerificationAttemptUseCase,
            CreateEmailVerificationAttemptArgs(user_id=world.user_ref_id),
            as_user=AS_GUEST,
        )
