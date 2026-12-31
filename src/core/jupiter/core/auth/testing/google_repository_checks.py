"""What the repository of Google accounts does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.auth.sub.google.root import (
    AuthGoogle,
    AuthGoogleNotFoundError,
    AuthGoogleRepository,
)
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.testing.builders import link_google
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(AuthGoogle), repository)


async def a_record_is_found_by_its_subject(world: World) -> None:
    """Which is how Google names the account that signed in."""
    created = await link_google(world, subject="subject-1")

    async with world.uow() as uow:
        found = await uow.get(AuthGoogleRepository).load_by_google_subject_id(
            GoogleSubjectId("subject-1")
        )

    assert found == created


async def an_unknown_subject_is_not_found(world: World) -> None:
    """With the error of the Google records."""
    async with world.uow() as uow:
        with pytest.raises(AuthGoogleNotFoundError):
            await uow.get(AuthGoogleRepository).load_by_google_subject_id(
                GoogleSubjectId("nobody")
            )


async def all_records_are_found_across_users(world: World) -> None:
    """For the daily sync, which goes through every one."""
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    ada_auth = await link_google(world, subject="subject-ada")
    bob_auth = await link_google(world, bob, subject="subject-bob")

    async with world.uow() as uow:
        found = await uow.get(AuthGoogleRepository).find_all_auth()

    assert sorted(found, key=lambda a: str(a.ref_id)) == sorted(
        [ada_auth, bob_auth], key=lambda a: str(a.ref_id)
    )
