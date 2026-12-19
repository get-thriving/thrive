"""What the repository of Apple accounts does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.auth.sub.apple.root import (
    AuthApple,
    AuthAppleNotFoundError,
    AuthAppleRepository,
)
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.testing.builders import link_apple
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(AuthApple), repository)


async def a_record_is_found_by_its_subject(world: World) -> None:
    """Which is how Apple names the account that signed in."""
    created = await link_apple(world, subject="subject-1")

    async with world.uow() as uow:
        found = await uow.get(AuthAppleRepository).load_by_apple_subject_id(
            AppleSubjectId("subject-1")
        )

    assert found == created


async def an_unknown_subject_is_not_found(world: World) -> None:
    """With the error of the Apple records."""
    async with world.uow() as uow:
        with pytest.raises(AuthAppleNotFoundError):
            await uow.get(AuthAppleRepository).load_by_apple_subject_id(
                AppleSubjectId("nobody")
            )


async def all_records_are_found_across_users(world: World) -> None:
    """For the daily sync, which goes through every one."""
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    ada_auth = await link_apple(world, subject="subject-ada")
    bob_auth = await link_apple(world, bob, subject="subject-bob")

    async with world.uow() as uow:
        found = await uow.get(AuthAppleRepository).find_all_auth()

    assert sorted(found, key=lambda a: str(a.ref_id)) == sorted(
        [ada_auth, bob_auth], key=lambda a: str(a.ref_id)
    )
