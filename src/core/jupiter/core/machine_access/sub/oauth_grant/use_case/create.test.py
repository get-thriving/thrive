"""Tests for starting an OAuth grant."""

import pytest
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_challenge_method import (
    PkceCodeChallengeMethod,
)
from jupiter.core.machine_access.sub.oauth_grant.root import (
    InvalidOAuthRequestError,
    OAuthGrant,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.create import (
    OAuthGrantCreateArgs,
    OAuthGrantCreateUseCase,
)
from jupiter.core.machine_access.testing.builders import (
    CHALLENGE,
    CLIENT,
    REDIRECT,
    RESOURCE,
    machine_access_domain_ref_id,
    start_grant,
)
from jupiter.core.testing.world import World


async def test_a_grant_waits_for_its_code_to_be_redeemed(world: World) -> None:
    """The app gets a one-time code; the storage keeps only its hash."""
    code = await start_grant(world)

    async with world.uow() as uow:
        grant = await uow.get_for(OAuthGrant).load_by_id(code.grant_ref_id)

    assert grant.machine_access_domain.ref_id == await machine_access_domain_ref_id(
        world
    )
    assert grant.client_id == CLIENT
    assert grant.redirect_uri == REDIRECT
    assert grant.resource == RESOURCE
    assert grant.code_challenge == CHALLENGE
    assert grant.code_hash.check_against(code.secret)
    assert not grant.code_redeemed
    assert grant.status_at(world.time.get_current_time()) == OAuthGrantStatus.PENDING


async def test_a_redirect_to_a_site_we_do_not_know_is_refused(world: World) -> None:
    """The code must only ever go to the app the user consented to."""
    with pytest.raises(InvalidOAuthRequestError):
        await world.execute(
            OAuthGrantCreateUseCase,
            OAuthGrantCreateArgs(
                client_id=CLIENT,
                redirect_uri=SystemUrl("https://evil.example.com/callback"),
                resource=RESOURCE,
                code_challenge=CHALLENGE,
                code_challenge_method=PkceCodeChallengeMethod.S256,
            ),
        )

    async with world.uow() as uow:
        grants = await uow.get_for(OAuthGrant).find_all(
            parent_ref_id=await machine_access_domain_ref_id(world),
            allow_archived=True,
        )
    assert grants == []
