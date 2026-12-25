"""Tests for revoking the Apple token of a user whose account closes."""

import logging

import pytest
from jupiter.core.auth.service.urgent_clear_auth_info_for_user import (
    UrgentClearAuthInfoForUser,
)
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.testing.builders import (
    apple_refresh_token_plain,
    link_apple,
    link_google,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.testing.world import World

_STORED = "t-stored"


async def _clear(world: World, client: FakeAppleOauthClient | None) -> None:
    async with world.uow() as uow:
        await UrgentClearAuthInfoForUser(client).do_it(
            uow, world.domain_context(), await world.user()
        )


async def _auth(world: World) -> AuthApple:
    async with world.uow() as uow:
        return await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)


# The Apple token is only dropped once Apple has revoked it.
async def test_accepted_revoke_clears_the_token(world: World) -> None:
    """Apple took it, so ours goes."""
    client = FakeAppleOauthClient()
    await link_apple(world, refresh_token=_STORED)

    await _clear(world, client)

    auth = await _auth(world)
    assert client.revoked_at_apple == [_STORED]
    assert apple_refresh_token_plain(auth.refresh_token) == apple_refresh_token_plain(
        client.cleared_refresh_token()
    )
    assert auth.refresh_token_expired


async def test_failed_revoke_keeps_the_token_to_try_again(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """Apple didn't, so the cron has something to retry with."""
    client = FakeAppleOauthClient()
    client.broken.add(_STORED)
    await link_apple(world, refresh_token=_STORED)

    with caplog.at_level(logging.ERROR):
        await _clear(world, client)

    auth = await _auth(world)
    assert apple_refresh_token_plain(auth.refresh_token) == _STORED
    assert not auth.refresh_token_expired
    assert "Apple token revoke failed" in caplog.text


async def test_an_expired_token_is_not_sent_to_apple(world: World) -> None:
    """Apple no longer knows it."""
    client = FakeAppleOauthClient()
    linked = await link_apple(world, refresh_token=_STORED)
    async with world.uow() as uow:
        await uow.get_for(AuthApple).save(
            linked.expire_refresh_token(world.domain_context())
        )

    await _clear(world, client)

    assert client.revoked_at_apple == []


async def test_without_apple_set_up_the_token_is_kept_and_logged(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """When Apple was turned off after people linked it: one to look into."""
    await link_apple(world, refresh_token=_STORED)

    with caplog.at_level(logging.ERROR):
        await _clear(world, None)

    assert not (await _auth(world)).refresh_token_expired
    assert "Apple OAuth client is not configured" in caplog.text


async def test_nothing_is_sent_for_a_user_without_apple(world: World) -> None:
    """Google and local accounts have nothing to revoke."""
    client = FakeAppleOauthClient()
    await link_google(world)

    await _clear(world, client)

    assert client.revoked_at_apple == []
