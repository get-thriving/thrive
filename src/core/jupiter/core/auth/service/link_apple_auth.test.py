"""Tests for linking a Apple account to a user."""

import pytest
from jupiter.core.auth.service.auth_link_errors import (
    AuthMethodAlreadyLinkedError,
    ProviderAccountLinkedElsewhereError,
)
from jupiter.core.auth.service.link_apple_auth import LinkAppleAuthService
from jupiter.core.auth.sub.apple.root import AuthApple, AuthAppleNotFoundError
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.sub.apple.user_info import AppleUserInfo
from jupiter.core.auth.testing.builders import (
    apple_refresh_token_plain,
    apple_user_info,
    link_apple,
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
    world: World, user_info: AppleUserInfo, user_ref_id: EntityId | None = None
) -> None:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id or world.user_ref_id)
        await LinkAppleAuthService().do_it(uow, world.domain_context(), user, user_info)


async def test_the_account_is_linked_with_its_token(world: World) -> None:
    """The user can sign in with Apple from now on."""
    await _link(world, apple_user_info(subject="s-1", refresh_token=_TOK))

    async with world.uow() as uow:
        auth = await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)
    assert auth.apple_subject_id == AppleSubjectId("s-1")
    assert apple_refresh_token_plain(auth.refresh_token) == _TOK
    assert not auth.refresh_token_expired


async def test_an_account_already_linked_to_the_user_is_refused(
    world: World,
) -> None:
    """Linking it twice changes nothing."""
    await link_apple(world, subject="s-1")

    with pytest.raises(AuthMethodAlreadyLinkedError):
        await _link(world, apple_user_info(subject="s-1"))


async def test_an_account_linked_to_someone_else_is_refused(world: World) -> None:
    """One Apple account signs in to one user."""
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await link_apple(world, bob, subject="s-1")

    with pytest.raises(ProviderAccountLinkedElsewhereError):
        await _link(world, apple_user_info(subject="s-1"))


async def test_a_second_apple_account_is_refused(world: World) -> None:
    """The first must be unlinked before another one goes in."""
    await link_apple(world, subject="s-1")

    with pytest.raises(AuthMethodAlreadyLinkedError, match="Unlink it first"):
        await _link(world, apple_user_info(subject="s-2"))


async def test_an_account_without_a_refresh_token_is_refused(world: World) -> None:
    """Without one the daily check could not tell whether access was revoked."""
    with pytest.raises(InputValidationError, match="refresh token"):
        await _link(world, apple_user_info(refresh_token=None))

    async with world.uow() as uow:
        with pytest.raises(AuthAppleNotFoundError):
            await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)


async def test_a_verified_apple_email_verifies_the_same_address(
    make_world: MakeWorld,
) -> None:
    """Apple has checked the address the user signed up with."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        await _link(world, apple_user_info(email="bob@example.com"), bob)

        async with world.uow() as uow:
            assert (await uow.get_for(User).load_by_id(bob)).verified


@pytest.mark.parametrize(
    ("email", "apple_verified"),
    [("other@example.com", True), ("bob@example.com", False)],
)
async def test_another_or_unverified_address_does_not_verify(
    make_world: MakeWorld, email: str, apple_verified: bool
) -> None:
    """Only an address Apple checked, and which is the user's, counts."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        await _link(world, apple_user_info(email=email, verified=apple_verified), bob)

        async with world.uow() as uow:
            assert not (await uow.get_for(User).load_by_id(bob)).verified
