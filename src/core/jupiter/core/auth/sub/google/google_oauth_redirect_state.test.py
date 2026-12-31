"""Tests for the Google OAuth redirect state."""

import base64
import json

import pytest
from jupiter.core.auth.sub.google.google_oauth_redirect_state import (
    GoogleOauthRedirectState,
)
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.realm.realm import RealmDecodingError, WebRealm

_SUCCESS = SystemUrl("https://app.example.com/app/lifecycle/init/success")
_FAILURE = SystemUrl("https://app.example.com/app/lifecycle/login/local/login")


def _state_of(payload: object) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")


def _payload(**overrides: object) -> dict[str, object]:
    return {
        "v": 1,
        "nonce": "the-nonce",
        "callback_success_url": _SUCCESS.the_url,
        "callback_failure_url": _FAILURE.the_url,
    } | overrides


def test_new_states_have_fresh_nonces() -> None:
    """Every state gets a nonce of its own, and keeps the callback URLs."""
    first = GoogleOauthRedirectState.new(_SUCCESS, _FAILURE)
    second = GoogleOauthRedirectState.new(_SUCCESS, _FAILURE)

    assert first.nonce != second.nonce
    assert first.callback_success_url == _SUCCESS
    assert first.callback_failure_url == _FAILURE


def test_a_state_round_trips_through_the_web() -> None:
    """The state is unpadded base64url JSON, and decodes back to itself."""
    state = GoogleOauthRedirectState.new(_SUCCESS, _FAILURE)

    encoded = encoded_in(state, WebRealm)

    assert isinstance(encoded, str)
    assert "=" not in encoded
    assert (
        json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))["v"]
        == 1
    )
    assert decoded_in(GoogleOauthRedirectState, encoded, WebRealm) == state


def test_a_state_built_by_hand_decodes() -> None:
    """A state is read from its JSON, whatever padding it lost."""
    decoded = decoded_in(GoogleOauthRedirectState, _state_of(_payload()), WebRealm)

    assert decoded == GoogleOauthRedirectState(
        nonce="the-nonce", callback_success_url=_SUCCESS, callback_failure_url=_FAILURE
    )


@pytest.mark.parametrize(
    "raw",
    [
        12,
        "not base64 !!",
        _state_of("a string"),
        _state_of([1, 2]),
        _state_of(_payload(v=2)),
        _state_of(_payload(nonce=1)),
        _state_of(_payload(callback_success_url=None)),
        _state_of(_payload(callback_failure_url=3)),
        base64.urlsafe_b64encode(b"{not json").decode(),
    ],
)
def test_a_bad_state_is_refused(raw: object) -> None:
    """Anything that isn't a version 1 state with string fields is refused."""
    with pytest.raises(RealmDecodingError):
        decoded_in(GoogleOauthRedirectState, raw, WebRealm)  # type: ignore[arg-type]
