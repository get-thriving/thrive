"""Tests for swapping an OAuth refresh token for fresh tokens."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.client_id import OAuthClientId
from jupiter.core.machine_access.sub.oauth_grant.oauth_refresh_token_external import (
    OAuthRefreshTokenExternal,
)
from jupiter.core.machine_access.sub.oauth_grant.oauth_secret_plain import (
    OAuthSecretPlain,
)
from jupiter.core.machine_access.sub.oauth_grant.root import (
    REFRESH_EXPIRES_IN_MINS,
    InvalidOAuthGrantError,
    OAuthGrant,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.archive import (
    OAuthGrantArchiveArgs,
    OAuthGrantArchiveUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.token_refresh import (
    OAuthTokenRefreshArgs,
    OAuthTokenRefreshResult,
    OAuthTokenRefreshUseCase,
)
from jupiter.core.machine_access.testing.builders import CLIENT, connected_grant
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId


async def _refresh(
    world: World,
    refresh_token: OAuthRefreshTokenExternal,
    client_id: OAuthClientId = CLIENT,
) -> OAuthTokenRefreshResult:
    return await world.execute(
        OAuthTokenRefreshUseCase,
        OAuthTokenRefreshArgs(refresh_token=refresh_token, client_id=client_id),
        as_user=AS_GUEST,
    )


async def _grant(world: World, ref_id: EntityId) -> OAuthGrant:
    async with world.uow() as uow:
        return await uow.get_for(OAuthGrant).load_by_id(ref_id, allow_archived=True)


async def test_a_refresh_gives_a_new_token_and_a_new_refresh_token(
    world: World,
) -> None:
    """The old refresh token stops working; the new one carries on."""
    first = await connected_grant(world)

    result = await _refresh(world, first)

    token = world.verify_auth_token(result.auth_token_ext)
    assert token.user_ref_id == world.user_ref_id
    assert token.expiration_time == token.issue_time.add_minutes(60)
    assert result.refresh_token.grant_ref_id == first.grant_ref_id
    assert result.refresh_token.secret != first.secret
    again = await _refresh(world, result.refresh_token)
    assert again.refresh_token.secret != result.refresh_token.secret


async def test_a_replayed_refresh_token_ends_the_grant(world: World) -> None:
    """A replaced token coming back means it leaked: the grant is revoked."""
    first = await connected_grant(world)
    second = (await _refresh(world, first)).refresh_token

    with pytest.raises(InvalidOAuthGrantError, match="already used"):
        await _refresh(world, first)

    assert (await _grant(world, first.grant_ref_id)).archived
    with pytest.raises(InvalidOAuthGrantError, match="revoked"):
        await _refresh(world, second)


async def test_a_refresh_for_another_client_is_refused(world: World) -> None:
    """The grant is for the app the user consented to."""
    first = await connected_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="does not match"):
        await _refresh(world, first, OAuthClientId("another-client"))

    assert not (await _grant(world, first.grant_ref_id)).archived


async def test_a_wrong_refresh_token_is_refused(world: World) -> None:
    """The grant's id alone is not enough."""
    first = await connected_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="does not match"):
        await _refresh(
            world,
            OAuthRefreshTokenExternal(
                grant_ref_id=first.grant_ref_id, secret=OAuthSecretPlain.generate()
            ),
        )


async def test_an_unknown_refresh_token_is_refused(world: World) -> None:
    """There is no grant behind it."""
    first = await connected_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="Unknown"):
        await _refresh(
            world,
            OAuthRefreshTokenExternal(
                grant_ref_id=EntityId("9999"), secret=first.secret
            ),
        )


async def test_a_refresh_token_runs_out(world: World) -> None:
    """An app that stays away too long has to ask the user again."""
    first = await connected_grant(world)
    world.time.advance(minutes=REFRESH_EXPIRES_IN_MINS)

    with pytest.raises(InvalidOAuthGrantError, match="expired"):
        await _refresh(world, first)


async def test_a_revoked_grant_cannot_be_refreshed(world: World) -> None:
    """Revoking is how the user disconnects an app."""
    first = await connected_grant(world)
    await world.execute(
        OAuthGrantArchiveUseCase, OAuthGrantArchiveArgs(ref_id=first.grant_ref_id)
    )

    with pytest.raises(InvalidOAuthGrantError, match="revoked"):
        await _refresh(world, first)
