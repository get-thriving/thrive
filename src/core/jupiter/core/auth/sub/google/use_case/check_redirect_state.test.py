"""Tests for checking the state a Google sign in comes back with."""

import base64
import json

import pytest
from jupiter.core.auth.sub.google.use_case.check_redirect_state import (
    AuthGoogleCheckRedirectStateArgs,
    AuthGoogleCheckRedirectStateUseCase,
)
from jupiter.core.auth.sub.google.use_case.get_authorisation_url import (
    AuthGoogleGetAuthorisationUrlArgs,
    AuthGoogleGetAuthorisationUrlUseCase,
)
from jupiter.core.auth.testing.builders import oauth_properties
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.framework.errors import InputValidationError

_SUCCESS = SystemUrl("https://app.example.com/app/init/success")
_FAILURE = SystemUrl("https://app.example.com/app/login")


async def _a_state(world: World) -> str:
    result = await world.execute(
        AuthGoogleGetAuthorisationUrlUseCase,
        AuthGoogleGetAuthorisationUrlArgs(
            ready_url=SystemUrl("https://app.example.com/ready"),
            callback_success_url=_SUCCESS,
            callback_failure_url=_FAILURE,
        ),
        as_user=AS_GUEST,
    )
    return result.state


def _forged(callback: str) -> str:
    payload = {
        "v": 1,
        "nonce": "n",
        "callback_success_url": callback,
        "callback_failure_url": callback,
    }
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()


async def test_a_state_made_here_gives_its_callbacks(make_world: MakeWorld) -> None:
    """The ready route can send the user on to where the sign in started."""
    async with make_world(
        global_properties=oauth_properties(),
        google_oauth_client=FakeGoogleOauthClient(),
    ) as world:
        state = await _a_state(world)
        result = await world.execute(
            AuthGoogleCheckRedirectStateUseCase,
            AuthGoogleCheckRedirectStateArgs(state=state),
            as_user=AS_GUEST,
        )

    assert result.callback_success_url == _SUCCESS
    assert result.callback_failure_url == _FAILURE


async def test_a_state_someone_wrote_is_refused(make_world: MakeWorld) -> None:
    """A callback of an attacker's own would get the user's code."""
    async with make_world(
        global_properties=oauth_properties(),
        google_oauth_client=FakeGoogleOauthClient(),
    ) as world:
        state = await _a_state(world)
        signature = state.rsplit(".", 1)[1]
        for forged in [
            _forged("https://evil.onrender.com/steal"),
            f"{_forged('https://evil.onrender.com/steal')}.{signature}",
        ]:
            with pytest.raises(InputValidationError, match="not ours"):
                await world.execute(
                    AuthGoogleCheckRedirectStateUseCase,
                    AuthGoogleCheckRedirectStateArgs(state=forged),
                    as_user=AS_GUEST,
                )


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not configured"):
        await world.execute(
            AuthGoogleCheckRedirectStateUseCase,
            AuthGoogleCheckRedirectStateArgs(state="x.y"),
            as_user=AS_GUEST,
        )


async def test_a_deployment_without_a_client_is_misconfigured(
    make_world: MakeWorld,
) -> None:
    """Google is on, but nothing was set up to talk to it."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(RuntimeError, match="not configured"):
            await world.execute(
                AuthGoogleCheckRedirectStateUseCase,
                AuthGoogleCheckRedirectStateArgs(state="x.y"),
                as_user=AS_GUEST,
            )
