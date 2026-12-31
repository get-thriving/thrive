"""Tests for linking a Google account to a user."""

import pytest
from jupiter.core.auth.service.auth_link_errors import (
    AuthMethodAlreadyLinkedError,
    ProviderAccountLinkedElsewhereError,
)
from jupiter.core.auth.service.link_google_auth import LinkGoogleAuthService
from jupiter.core.auth.sub.google.root import AuthGoogle, AuthGoogleNotFoundError
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.user_info import GoogleUserInfo
from jupiter.core.auth.testing.builders import (
    google_refresh_token_plain,
    google_user_info,
    link_google,
    unverified_user,
    verifying_properties,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_TOK = "tok"


async def _link(
    world: World, user_info: GoogleUserInfo, user_ref_id: EntityId | None = None
) -> None:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id or world.user_ref_id)
        await LinkGoogleAuthService().do_it(
            uow, world.domain_context(), user, user_info
        )


async def test_the_account_is_linked_with_its_token(world: World) -> None:
    """The user can sign in with Google from now on."""
    await _link(world, google_user_info(subject="s-1", refresh_token=_TOK))

    async with world.uow() as uow:
        auth = await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)
    assert auth.google_subject_id == GoogleSubjectId("s-1")
    assert google_refresh_token_plain(auth.refresh_token) == _TOK
    assert not auth.refresh_token_expired


async def test_an_account_already_linked_to_the_user_is_refused(
    world: World,
) -> None:
    """Linking it twice changes nothing."""
    await link_google(world, subject="s-1")

    with pytest.raises(AuthMethodAlreadyLinkedError):
        await _link(world, google_user_info(subject="s-1"))


async def test_an_account_linked_to_someone_else_is_refused(world: World) -> None:
    """One Google account signs in to one user."""
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await link_google(world, bob, subject="s-1")

    with pytest.raises(ProviderAccountLinkedElsewhereError):
        await _link(world, google_user_info(subject="s-1"))


async def test_a_second_google_account_is_refused(world: World) -> None:
    """The first must be unlinked before another one goes in."""
    await link_google(world, subject="s-1")

    with pytest.raises(AuthMethodAlreadyLinkedError, match="Unlink it first"):
        await _link(world, google_user_info(subject="s-2"))


async def test_an_account_without_a_refresh_token_is_refused(world: World) -> None:
    """Without one the daily sync could not keep the profile up to date."""
    with pytest.raises(InputValidationError, match="refresh token"):
        await _link(world, google_user_info(refresh_token=None))

    async with world.uow() as uow:
        with pytest.raises(AuthGoogleNotFoundError):
            await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)


async def test_a_verified_google_email_verifies_the_same_address(
    make_world: MakeWorld,
) -> None:
    """Google has checked the address the user signed up with."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        await _link(world, google_user_info(email="bob@example.com"), bob)

        async with world.uow() as uow:
            assert (await uow.get_for(User).load_by_id(bob)).verified


@pytest.mark.parametrize(
    ("email", "google_verified"),
    [("other@example.com", True), ("bob@example.com", False)],
)
async def test_another_or_unverified_address_does_not_verify(
    make_world: MakeWorld, email: str, google_verified: bool
) -> None:
    """Only an address Google checked, and which is the user's, counts."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        await _link(world, google_user_info(email=email, verified=google_verified), bob)

        async with world.uow() as uow:
            assert not (await uow.get_for(User).load_by_id(bob)).verified
