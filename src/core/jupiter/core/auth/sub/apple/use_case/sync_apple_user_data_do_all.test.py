"""Tests for the daily check of the users who sign in with Apple."""

import pytest
from jupiter.core.application.use_case.close_account import (
    CloseAccountArgs,
    CloseAccountUseCase,
)
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.sub.apple.use_case.sync_apple_user_data_do_all import (
    SyncAppleUserDataDoAllArgs,
    SyncAppleUserDataDoAllUseCase,
)
from jupiter.core.auth.testing.builders import (
    apple_refresh_token_plain,
    link_apple,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.base.entity_id import EntityId

_T_1 = "t-1"
_T_BOB = "t-bob"
_T_REVOKED = "t-revoked"
_T_BOB_2 = "t-bob-2"
_T_2 = "t-2"


async def _sync(world: World) -> None:
    await world.execute(SyncAppleUserDataDoAllUseCase, SyncAppleUserDataDoAllArgs())


async def _auth(world: World, user_ref_id: EntityId) -> AuthApple:
    async with world.uow() as uow:
        return await uow.get_for(AuthApple).load_by_parent(user_ref_id)


async def test_a_rotated_token_is_stored(make_world: MakeWorld) -> None:
    """Apple handed out a new one, and the old one stops working."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        await link_apple(world, refresh_token=_T_1)
        client.rotations[_T_1] = _T_2

        await _sync(world)

        auth = await _auth(world, world.user_ref_id)

    assert client.validated == [_T_1]
    assert apple_refresh_token_plain(auth.refresh_token) == _T_2
    assert not auth.refresh_token_expired


async def test_a_token_apple_kept_is_left_alone(make_world: MakeWorld) -> None:
    """Apple usually answers without a new token."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        linked = await link_apple(world, refresh_token=_T_1)

        await _sync(world)

        auth = await _auth(world, world.user_ref_id)

    assert auth == linked


async def test_an_expired_token_is_not_used(make_world: MakeWorld) -> None:
    """The user has to sign in again first."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        linked = await link_apple(world, refresh_token=_T_1)
        async with world.uow() as uow:
            await uow.get_for(AuthApple).save(
                linked.expire_refresh_token(world.domain_context())
            )

        await _sync(world)

    assert client.validated == []


async def test_a_revoked_token_is_cleared_and_the_others_go_on(
    make_world: MakeWorld,
) -> None:
    """The user took Thrive's access back, which says nothing of anyone else."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await link_apple(world, subject="s-ada", refresh_token=_T_REVOKED)
        await link_apple(world, bob, subject="s-bob", refresh_token=_T_BOB)
        client.revoked.add(_T_REVOKED)
        client.rotations[_T_BOB] = _T_BOB_2

        await _sync(world)

        revoked = await _auth(world, world.user_ref_id)
        bobs = await _auth(world, bob)

    assert revoked.refresh_token_expired
    assert apple_refresh_token_plain(revoked.refresh_token) == ""
    assert apple_refresh_token_plain(bobs.refresh_token) == _T_BOB_2


async def test_a_user_who_fails_is_skipped_and_the_others_go_on(
    make_world: MakeWorld,
) -> None:
    """Their token is checked again the next day."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        linked = await link_apple(world, subject="s-ada", refresh_token=_T_1)
        await link_apple(world, bob, subject="s-bob", refresh_token=_T_BOB)
        client.broken.add(_T_1)
        client.rotations[_T_BOB] = _T_BOB_2

        await _sync(world)

        adas = await _auth(world, world.user_ref_id)
        bobs = await _auth(world, bob)

    assert adas == linked
    assert apple_refresh_token_plain(bobs.refresh_token) == _T_BOB_2


async def test_a_deployment_without_apple_skips_it(make_world: MakeWorld) -> None:
    """It only signs in with a password, whatever records are left."""
    client = FakeAppleOauthClient()
    async with make_world(apple_oauth_client=client) as world:
        await link_apple(world, refresh_token=_T_1)

        await _sync(world)

    assert client.validated == []


async def test_a_deployment_without_a_client_is_misconfigured(
    make_world: MakeWorld,
) -> None:
    """Apple is on, but nothing was set up to talk to it."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(RuntimeError, match="not configured"):
            await _sync(world)


async def test_a_closed_account_is_left_alone(make_world: MakeWorld) -> None:
    """Its Apple link outlives it, but there is no one to sync."""
    client = FakeAppleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await link_apple(
            world, bob, subject="s-bob", refresh_token="t-closed"
        )  # nosec B106 - not a real secret
        await world.execute(CloseAccountUseCase, CloseAccountArgs(), as_user=bob)

        await _sync(world)

    assert client.validated == []
