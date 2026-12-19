"""Tests for exchanging an OAuth code for tokens."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.sub.oauth_grant.client_id import OAuthClientId
from jupiter.core.machine_access.sub.oauth_grant.oauth_code_external import (
    OAuthCodeExternal,
)
from jupiter.core.machine_access.sub.oauth_grant.oauth_secret_plain import (
    OAuthSecretPlain,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_verifier import (
    PkceCodeVerifier,
)
from jupiter.core.machine_access.sub.oauth_grant.root import (
    CODE_EXPIRES_IN_MINS,
    InvalidOAuthGrantError,
    OAuthGrant,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.archive import (
    OAuthGrantArchiveArgs,
    OAuthGrantArchiveUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.token_exchange import (
    OAuthTokenExchangeArgs,
    OAuthTokenExchangeResult,
    OAuthTokenExchangeUseCase,
)
from jupiter.core.machine_access.testing.builders import (
    CLIENT,
    REDIRECT,
    RESOURCE,
    VERIFIER,
    start_grant,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId


async def _exchange(
    world: World,
    code: OAuthCodeExternal,
    *,
    verifier: PkceCodeVerifier = VERIFIER,
    client_id: OAuthClientId = CLIENT,
) -> OAuthTokenExchangeResult:
    return await world.execute(
        OAuthTokenExchangeUseCase,
        OAuthTokenExchangeArgs(
            code=code,
            code_verifier=verifier,
            client_id=client_id,
            redirect_uri=REDIRECT,
            resource=RESOURCE,
        ),
        as_user=AS_GUEST,
    )


async def _grant(world: World, ref_id: EntityId) -> OAuthGrant:
    async with world.uow() as uow:
        return await uow.get_for(OAuthGrant).load_by_id(ref_id, allow_archived=True)


async def test_a_code_is_exchanged_for_an_mcp_token_and_a_refresh_token(
    world: World,
) -> None:
    """The token acts as the user who consented, for an hour."""
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    code = await start_grant(world, as_user=other_user)

    result = await _exchange(world, code)

    token = world.verify_auth_token(result.auth_token_ext)
    assert token.user_ref_id == other_user
    assert token.expiration_time == token.issue_time.add_minutes(60)
    assert result.expires_in_secs > 0
    assert result.refresh_token.grant_ref_id == code.grant_ref_id
    grant = await _grant(world, code.grant_ref_id)
    assert grant.code_redeemed
    assert grant.refresh_hash.check_against(result.refresh_token.secret)


async def test_a_code_used_twice_ends_the_grant(world: World) -> None:
    """Seeing a code again means it leaked."""
    code = await start_grant(world)
    await _exchange(world, code)

    with pytest.raises(InvalidOAuthGrantError, match="already redeemed"):
        await _exchange(world, code)

    assert (await _grant(world, code.grant_ref_id)).archived


async def test_a_wrong_verifier_is_refused_and_the_code_stays(world: World) -> None:
    """Only whoever started the flow can finish it; the grant is not touched."""
    code = await start_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="PKCE"):
        await _exchange(world, code, verifier=PkceCodeVerifier("a" * 43))

    grant = await _grant(world, code.grant_ref_id)
    assert not grant.code_redeemed
    assert not grant.archived
    await _exchange(world, code)


async def test_a_request_for_another_client_is_refused(world: World) -> None:
    """The code is for the app the user consented to."""
    code = await start_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="does not match"):
        await _exchange(world, code, client_id=OAuthClientId("another-client"))


async def test_a_wrong_code_is_refused(world: World) -> None:
    """The grant's id alone is not enough."""
    code = await start_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="Code does not match"):
        await _exchange(
            world,
            OAuthCodeExternal(
                grant_ref_id=code.grant_ref_id, secret=OAuthSecretPlain.generate()
            ),
        )


async def test_an_unknown_code_is_refused(world: World) -> None:
    """There is no grant behind it."""
    code = await start_grant(world)

    with pytest.raises(InvalidOAuthGrantError, match="Unknown"):
        await _exchange(
            world, OAuthCodeExternal(grant_ref_id=EntityId("9999"), secret=code.secret)
        )


async def test_a_code_runs_out(world: World) -> None:
    """It is good for a few minutes only."""
    code = await start_grant(world)
    world.time.advance(minutes=CODE_EXPIRES_IN_MINS)

    with pytest.raises(InvalidOAuthGrantError, match="expired"):
        await _exchange(world, code)


async def test_a_revoked_grant_has_no_code_to_exchange(world: World) -> None:
    """Revoking it before the app finished the flow ends it."""
    code = await start_grant(world)
    await world.execute(
        OAuthGrantArchiveUseCase, OAuthGrantArchiveArgs(ref_id=code.grant_ref_id)
    )

    with pytest.raises(InvalidOAuthGrantError, match="revoked"):
        await _exchange(world, code)
