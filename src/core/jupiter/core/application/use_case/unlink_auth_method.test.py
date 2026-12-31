"""Tests for removing a way of signing in from an account."""

import pytest
from jupiter.core.application.use_case.unlink_auth_method import (
    UnlinkAuthMethodArgs,
    UnlinkAuthMethodUseCase,
)
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.service.auth_link_errors import (
    AuthMethodNotLinkedError,
    CannotRemoveLastAuthMethodError,
)
from jupiter.core.auth.service.load_linked_auth_methods import (
    LoadLinkedAuthMethodsService,
)
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.auth.testing.builders import (
    link_apple,
    link_google,
    new_recovery_token,
    oauth_properties,
    without_a_password,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.storage.repository import EntityNotFoundError


async def _linked(world: World) -> set[UserAuthMethod]:
    async with world.uow() as uow:
        return set(await LoadLinkedAuthMethodsService().do_it(uow, world.user_ref_id))


async def _unlink(world: World, method: UserAuthMethod) -> None:
    await world.execute(UnlinkAuthMethodUseCase, UnlinkAuthMethodArgs(method))


async def test_the_password_is_removed_with_its_recovery_token(world: World) -> None:
    """Google is left to sign in with."""
    await link_google(world)
    await new_recovery_token(world)
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)

    await _unlink(world, UserAuthMethod.LOCAL)

    assert await _linked(world) == {UserAuthMethod.GOOGLE}
    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(RecoveryToken).load_by_parent(auth.ref_id)


async def test_google_is_removed(world: World) -> None:
    """The password is left."""
    await link_google(world)

    await _unlink(world, UserAuthMethod.GOOGLE)

    assert await _linked(world) == {UserAuthMethod.LOCAL}


async def test_apple_is_removed_and_its_token_revoked(make_world: MakeWorld) -> None:
    """As Apple asks of anyone who stops using its token."""
    apple = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=apple
    ) as world:
        await link_apple(
            world, refresh_token="apple-refresh-7"
        )  # nosec B106 - not a real secret

        await _unlink(world, UserAuthMethod.APPLE)

        assert await _linked(world) == {UserAuthMethod.LOCAL}
    assert apple.revoked_at_apple == ["apple-refresh-7"]


async def test_a_method_not_linked_is_refused(world: World) -> None:
    """Nothing changes."""
    await link_google(world)

    with pytest.raises(AuthMethodNotLinkedError):
        await _unlink(world, UserAuthMethod.APPLE)

    assert await _linked(world) == {UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE}


async def test_the_last_method_cannot_be_removed(world: World) -> None:
    """The account could not be signed in to again."""
    with pytest.raises(CannotRemoveLastAuthMethodError):
        await _unlink(world, UserAuthMethod.LOCAL)

    await link_google(world)
    await without_a_password(world)
    with pytest.raises(CannotRemoveLastAuthMethodError):
        await _unlink(world, UserAuthMethod.GOOGLE)


async def test_a_password_with_no_recovery_token_is_removed(world: World) -> None:
    """There is nothing more to remove with it."""
    await link_google(world)
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(world.user_ref_id)
        await uow.get_for(RecoveryToken).remove_by_parent(
            world.domain_context(), auth.ref_id
        )

    await _unlink(world, UserAuthMethod.LOCAL)

    assert await _linked(world) == {UserAuthMethod.GOOGLE}
