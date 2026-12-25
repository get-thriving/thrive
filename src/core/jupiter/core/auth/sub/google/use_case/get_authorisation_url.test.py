"""Tests for building the address that sends someone to sign in with Google."""

import urllib.parse

import pytest
from jupiter.core.auth.sub.google.use_case.get_authorisation_url import (
    AuthGoogleGetAuthorisationUrlArgs,
    AuthGoogleGetAuthorisationUrlUseCase,
)
from jupiter.core.auth.testing.builders import oauth_properties
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.framework.errors import InputValidationError

_ARGS = AuthGoogleGetAuthorisationUrlArgs(
    ready_url=SystemUrl("https://app.example.com/app/lifecycle/init/google/ready"),
    callback_success_url=SystemUrl("https://app.example.com/app/init/success"),
    callback_failure_url=SystemUrl("https://app.example.com/app/login"),
)


async def test_it_sends_to_google_with_a_state(make_world: MakeWorld) -> None:
    """Google sends the user back to the ready URL, with the same state."""
    async with make_world(
        global_properties=oauth_properties(),
        google_oauth_client=FakeGoogleOauthClient(),
    ) as world:
        result = await world.execute(
            AuthGoogleGetAuthorisationUrlUseCase, _ARGS, as_user=AS_GUEST
        )

    url = urllib.parse.urlsplit(str(result.authorisation_url))
    query = urllib.parse.parse_qs(url.query)
    assert url.hostname == "accounts.google.com"
    assert query["redirect_uri"] == [_ARGS.ready_url.the_url]
    assert query["state"] == [result.state]
    assert query["access_type"] == ["offline"]


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not configured"):
        await world.execute(
            AuthGoogleGetAuthorisationUrlUseCase, _ARGS, as_user=AS_GUEST
        )


async def test_a_deployment_without_a_client_is_misconfigured(
    make_world: MakeWorld,
) -> None:
    """Google is on, but nothing was set up to talk to it."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(RuntimeError, match="not configured"):
            await world.execute(
                AuthGoogleGetAuthorisationUrlUseCase, _ARGS, as_user=AS_GUEST
            )
