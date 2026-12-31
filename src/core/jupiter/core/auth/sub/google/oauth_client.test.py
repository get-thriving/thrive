"""Tests for the Google OAuth client."""

import asyncio
import time
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass

import httpx2
import jupiter.core.auth.sub.google.oauth_client as oauth_client_module
import jwt
import pytest
from authlib.integrations.base_client.errors import OAuthError
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from jupiter.core.auth.oauth_redirect_state_signature import sign_oauth_redirect_state
from jupiter.core.auth.sub.google.google_oauth_redirect_state import (
    GoogleOauthRedirectState,
)
from jupiter.core.auth.sub.google.oauth_client import (
    GoogleOauthClient,
    GoogleRefreshTokenRevokedError,
)
from jupiter.core.auth.sub.google.refresh_token_encrypted import (
    GoogleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.google.refresh_token_plain import GoogleRefreshTokenPlain
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.codecs import decoded_in
from jupiter.core.testing.world import realm_codec_registry
from jupiter.core.users.name import UserName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import WebRealm

_ACCESS_TOKEN = "ya29.access"  # nosec B105 - made up for the test
_REFRESH_TOKEN = "1//refresh"  # nosec B105 - made up for the test
_NO_ACCESS_TOKEN = ""  # nosec B105 - made up for the test

_CLIENT_ID = "client-id.apps.googleusercontent.com"
_KEY = Fernet.generate_key().decode()
_READY = SystemUrl("https://app.example.com/app/lifecycle/init/google/ready")
_SUCCESS = SystemUrl("https://app.example.com/app/lifecycle/init/success")
_FAILURE = SystemUrl("https://app.example.com/app/lifecycle/login/local/login")
_PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@dataclass(frozen=True)
class _SigningKey:
    key: object


class _FakeJwks:
    """Hands out the test's public key, as Google's JWKS endpoint would its own."""

    def get_signing_key_from_jwt(self, token: str) -> _SigningKey:
        return _SigningKey(_PRIVATE_KEY.public_key())


def _id_token(audience: str = _CLIENT_ID, **claims: object) -> str:
    now = int(time.time())
    payload = {
        "iss": "https://accounts.google.com",
        "aud": audience,
        "iat": now,
        "exp": now + 600,
        "sub": "110169484474386276334",
        "email": "ada@example.com",
        "email_verified": True,
        "name": "Ada Lovelace",
        "picture": "https://lh3.googleusercontent.com/a/photo",
    } | claims
    return jwt.encode(payload, _PRIVATE_KEY, algorithm="RS256")


def _client() -> GoogleOauthClient:
    return GoogleOauthClient(
        client_id=_CLIENT_ID,
        client_secret="client-secret",  # nosec B106 - made up for the test
        refresh_token_encryption_key=_KEY,
        realm_codec_registry=realm_codec_registry(),
    )


@pytest.fixture(autouse=True)
def _fake_jwks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(oauth_client_module, "_cached_jwks_client", _FakeJwks())


def test_the_authorisation_url_carries_the_redirect_state() -> None:
    """The URL asks for offline access, and its state decodes to the callbacks."""
    url, state = _client().get_authorisation_url(_READY, _SUCCESS, _FAILURE)

    query = urllib.parse.parse_qs(urllib.parse.urlparse(url.the_url).query)
    assert url.the_url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert query["client_id"] == [_CLIENT_ID]
    assert query["redirect_uri"] == [_READY.the_url]
    assert query["scope"] == ["openid email profile"]
    assert query["access_type"] == ["offline"]
    assert query["state"] == [state]
    payload, _, signature = state.rpartition(".")
    assert signature != ""
    decoded = decoded_in(GoogleOauthRedirectState, payload, WebRealm)
    assert decoded.callback_success_url == _SUCCESS
    assert decoded.callback_failure_url == _FAILURE


def test_a_state_it_signed_checks_out() -> None:
    """The ready route gets back the callbacks the sign in started with."""
    _, state = _client().get_authorisation_url(_READY, _SUCCESS, _FAILURE)

    checked = _client().check_redirect_state(state)

    assert checked.callback_success_url == _SUCCESS
    assert checked.callback_failure_url == _FAILURE


def test_a_state_it_did_not_sign_is_refused() -> None:
    """Without the signature, or with the payload changed, it is not ours."""
    _, state = _client().get_authorisation_url(_READY, _SUCCESS, _FAILURE)
    payload, _, signature = state.rpartition(".")
    _, other = _client().get_authorisation_url(_READY, _FAILURE, _FAILURE)

    for forged in [payload, f"{other.rpartition('.')[0]}.{signature}"]:
        with pytest.raises(InputValidationError, match="not ours"):
            _client().check_redirect_state(forged)


def test_a_signed_state_that_is_not_a_state_is_refused() -> None:
    """Signed junk is still junk."""
    junk = sign_oauth_redirect_state("bm90LWpzb24", "the-secret")
    with pytest.raises(InputValidationError, match="invalid"):
        GoogleOauthClient(
            client_id=_CLIENT_ID,
            client_secret="the-secret",  # nosec B106 - made up for the test
            refresh_token_encryption_key=_KEY,
            realm_codec_registry=realm_codec_registry(),
        ).check_redirect_state(junk)


def test_a_code_is_exchanged_for_the_user_info(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The ID token is checked, and the refresh token comes back encrypted."""
    client = _client()
    exchanged: list[tuple[str, str | None]] = []

    async def fetch_token(url: str, *, code: str, redirect_uri: str | None) -> object:
        exchanged.append((code, redirect_uri))
        return {
            "access_token": _ACCESS_TOKEN,
            "id_token": _id_token(),
            "refresh_token": _REFRESH_TOKEN,
        }

    monkeypatch.setattr(client._client, "fetch_token", fetch_token)

    info = asyncio.run(client.get_user_info("the-code", _SUCCESS))

    assert exchanged == [("the-code", _SUCCESS.the_url)]
    assert info.google_subject_id.the_value == "110169484474386276334"
    assert info.user_name == UserName("Ada Lovelace")
    assert info.verified is True
    assert info.encrypted_refresh_token is not None
    assert info.encrypted_refresh_token.to_plain(_KEY) == GoogleRefreshTokenPlain(
        "1//refresh"
    )


def test_a_native_code_is_exchanged_without_a_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The native SDK's server code has no redirect URI."""
    client = _client()
    exchanged: list[str | None] = []

    async def fetch_token(url: str, *, code: str, redirect_uri: str | None) -> object:
        exchanged.append(redirect_uri)
        return {"access_token": _ACCESS_TOKEN, "id_token": _id_token()}

    monkeypatch.setattr(client._client, "fetch_token", fetch_token)

    info = asyncio.run(client.get_user_info_from_native_code("the-code"))

    assert exchanged == [None]
    assert info.encrypted_refresh_token is None


def test_a_token_answer_without_an_access_token_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A malformed answer from Google is an input error, not a crash."""
    client = _client()

    async def fetch_token(url: str, *, code: str, redirect_uri: str | None) -> object:
        return {"access_token": _NO_ACCESS_TOKEN, "id_token": _id_token()}

    monkeypatch.setattr(client._client, "fetch_token", fetch_token)

    with pytest.raises(InputValidationError):
        asyncio.run(client.get_user_info("the-code", _SUCCESS))


def test_an_id_token_for_another_client_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The ID token must be issued for this client."""
    client = _client()

    async def fetch_token(url: str, *, code: str, redirect_uri: str | None) -> object:
        return {"access_token": _ACCESS_TOKEN, "id_token": _id_token("someone-else")}

    monkeypatch.setattr(client._client, "fetch_token", fetch_token)
    monkeypatch.setattr(oauth_client_module, "PyJWKClient", lambda url: _FakeJwks())

    with pytest.raises(jwt.InvalidAudienceError):
        asyncio.run(client.get_user_info("the-code", _SUCCESS))


def test_a_revoked_refresh_token_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Google's invalid_grant means the user took the app's access away."""
    client = _client()

    async def refresh_token(url: str, *, refresh_token: str) -> object:
        raise OAuthError(error="invalid_grant", description="Token has been revoked.")

    monkeypatch.setattr(client._client, "refresh_token", refresh_token)
    token = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//refresh"), _KEY
    )

    with pytest.raises(GoogleRefreshTokenRevokedError):
        asyncio.run(client.sync_user_info_from_refresh_token(token))


def test_other_refresh_errors_are_passed_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only invalid_grant means revoked; anything else is raised as it is."""
    client = _client()

    async def refresh_token(url: str, *, refresh_token: str) -> object:
        raise OAuthError(error="server_error")

    monkeypatch.setattr(client._client, "refresh_token", refresh_token)
    token = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//refresh"), _KEY
    )

    with pytest.raises(OAuthError):
        asyncio.run(client.sync_user_info_from_refresh_token(token))


def test_the_cleared_refresh_token_decrypts_to_nothing() -> None:
    """A revoked token is replaced by an encrypted empty one."""
    assert _client().cleared_refresh_token().to_plain(_KEY) == (
        GoogleRefreshTokenPlain("")
    )


def _answering(
    answer: Callable[[httpx2.Request], httpx2.Response],
) -> GoogleOauthClient:
    return GoogleOauthClient(
        client_id=_CLIENT_ID,
        client_secret="client-secret",  # nosec B106 - made up for the test
        refresh_token_encryption_key=_KEY,
        realm_codec_registry=realm_codec_registry(),
        transport=httpx2.MockTransport(answer),
    )


_PROFILE = {
    "sub": "110169484474386276334",
    "email": "ada@example.com",
    "email_verified": True,
    "name": "Ada Lovelace",
}


def _google(
    refresh: dict[str, object], profile: httpx2.Response
) -> Callable[[httpx2.Request], httpx2.Response]:
    """Google's token endpoint answers `refresh`, its userinfo endpoint `profile`."""

    def answer(request: httpx2.Request) -> httpx2.Response:
        if str(request.url) == "https://oauth2.googleapis.com/token":
            return httpx2.Response(200, json=refresh)
        assert request.headers["Authorization"] == f"Bearer {_ACCESS_TOKEN}"
        return profile

    return answer


def _refresh_token() -> GoogleRefreshTokenEncrypted:
    return GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain(_REFRESH_TOKEN), _KEY
    )


async def test_a_refresh_token_gets_the_profile_of_now_and_any_new_token() -> None:
    """The profile comes from userinfo; a rotated refresh token is kept encrypted."""
    client = _answering(
        _google(
            {
                "access_token": _ACCESS_TOKEN,
                "refresh_token": "1//rotated",
            },  # nosec B105 - not a real secret
            httpx2.Response(200, json=_PROFILE),
        )
    )

    info = await client.sync_user_info_from_refresh_token(_refresh_token())

    assert info.user_name == UserName("Ada Lovelace")
    assert info.encrypted_refresh_token is not None
    assert info.encrypted_refresh_token.to_plain(_KEY) == GoogleRefreshTokenPlain(
        "1//rotated"
    )


async def test_an_empty_new_refresh_token_is_none() -> None:
    """The one the user has stays the one to use."""
    client = _answering(
        _google(
            {
                "access_token": _ACCESS_TOKEN,
                "refresh_token": "",
            },  # nosec B105 - not a real secret
            httpx2.Response(200, json=_PROFILE),
        )
    )

    info = await client.sync_user_info_from_refresh_token(_refresh_token())

    assert info.encrypted_refresh_token is None


@pytest.mark.parametrize(
    ("profile", "error"),
    [
        (httpx2.Response(401), "status 401"),
        (httpx2.Response(200, json={"sub": "1"}), None),
    ],
)
async def test_a_profile_google_will_not_give_is_refused(
    profile: httpx2.Response, error: str | None
) -> None:
    """A refused userinfo request, or a profile with no email, is an input error."""
    client = _answering(_google({"access_token": _ACCESS_TOKEN}, profile))

    with pytest.raises(InputValidationError, match=error):
        await client.sync_user_info_from_refresh_token(_refresh_token())


async def test_closing_closes_the_client() -> None:
    """No connection is left open."""
    client = _answering(lambda request: httpx2.Response(200))

    await client.close()

    assert client._client.is_closed


def test_google_keys_are_fetched_once_and_again_when_they_changed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A token the cached keys do not check is checked with Google's keys of now."""
    made: list[str] = []

    class _Stale:
        def get_signing_key_from_jwt(self, token: str) -> _SigningKey:
            raise jwt.InvalidSignatureError("rotated")

    def jwks(url: str) -> _FakeJwks:
        made.append(url)
        return _FakeJwks()

    monkeypatch.setattr(oauth_client_module, "PyJWKClient", jwks)
    monkeypatch.setattr(oauth_client_module, "_cached_jwks_client", None)
    assert (
        oauth_client_module._get_jwks_client() is oauth_client_module._get_jwks_client()
    )
    monkeypatch.setattr(oauth_client_module, "_cached_jwks_client", _Stale())

    claims = _client()._decode_google_id_token(_id_token())

    assert claims["sub"] == "110169484474386276334"
    assert made == ["https://www.googleapis.com/oauth2/v3/certs"] * 2
