"""Tests for the Apple OAuth client."""

import asyncio
import time
from collections.abc import Callable
from types import SimpleNamespace
from typing import ClassVar, cast
from urllib.parse import parse_qs

import httpx2
import jupiter.core
import jwt
import pytest
from authlib.integrations.base_client.errors import OAuthError
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jupiter.core.auth.oauth_redirect_state_signature import sign_oauth_redirect_state
from jupiter.core.auth.sub.apple import oauth_client
from jupiter.core.auth.sub.apple.oauth_client import (
    AppleOauthClient,
    AppleRefreshTokenRevokedError,
)
from jupiter.core.auth.sub.apple.refresh_token_encrypted import (
    AppleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.common.system_url import SystemUrl
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jwt import PyJWKClient

_TEAM_ID = "TEAMID123"
_KEY_ID = "KEYID12345"
_SERVICES_ID = "com.example.thrive.service"
_NATIVE_CLIENT_ID = "com.example.thrive"


@pytest.fixture(scope="module")
def realm_codec_registry() -> ModuleExplorerRealmCodecRegistry:
    """Codec registry covering the core package."""
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)


def test_client_secret_jwt_claims(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The client secret is an ES256 JWT with Apple's required claims."""
    private_key = ec.generate_private_key(ec.SECP256R1())
    pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    client = AppleOauthClient(
        team_id=_TEAM_ID,
        key_id=_KEY_ID,
        services_id=_SERVICES_ID,
        private_key_pem=pem.replace("\n", "\\n"),
        refresh_token_encryption_key="unused",  # nosec B106
        realm_codec_registry=realm_codec_registry,
        native_client_id=_NATIVE_CLIENT_ID,
    )

    token = client._client_secret(_SERVICES_ID)
    assert client._client_secret(_SERVICES_ID) == token

    header = jwt.get_unverified_header(token)
    assert header["alg"] == "ES256"
    assert header["kid"] == _KEY_ID

    claims = jwt.decode(
        token,
        public_pem,
        algorithms=["ES256"],
        audience="https://appleid.apple.com",
    )
    assert claims["iss"] == _TEAM_ID
    assert claims["sub"] == _SERVICES_ID
    assert claims["exp"] - claims["iat"] == 60 * 60

    # The app signs in as its bundle id, so its secret names that as the subject.
    native_token = client._client_secret(_NATIVE_CLIENT_ID)
    assert native_token != token
    native_claims = jwt.decode(
        native_token,
        public_pem,
        algorithms=["ES256"],
        audience="https://appleid.apple.com",
    )
    assert native_claims["sub"] == _NATIVE_CLIENT_ID


def test_native_code_is_refused_without_a_native_client_id(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """A code with no redirect URI can't be exchanged unless the app id is set."""
    client = AppleOauthClient(
        team_id=_TEAM_ID,
        key_id=_KEY_ID,
        services_id=_SERVICES_ID,
        private_key_pem="unused",  # nosec B106
        refresh_token_encryption_key="unused",  # nosec B106
        realm_codec_registry=realm_codec_registry,
    )

    with pytest.raises(InputValidationError):
        asyncio.run(client.get_user_info_from_native_code("some-code", None))


def _plain_client(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry, private_key_pem: str
) -> AppleOauthClient:
    return AppleOauthClient(
        team_id=_TEAM_ID,
        key_id=_KEY_ID,
        services_id=_SERVICES_ID,
        private_key_pem=private_key_pem,
        refresh_token_encryption_key="unused",  # nosec B106
        realm_codec_registry=realm_codec_registry,
    )


def test_a_state_it_signed_checks_out(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The ready route gets back the callbacks the sign in started with.

    The key is the same however the environment mangled the PEM.
    """
    success = SystemUrl("https://app.example.com/app/init/success")
    failure = SystemUrl("https://app.example.com/app/login")
    pem = "-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----"
    _, state = _plain_client(realm_codec_registry, pem).get_authorisation_url(
        SystemUrl("https://app.example.com/ready"), success, failure
    )

    checked = _plain_client(
        realm_codec_registry, pem.replace("\\n", " ")
    ).check_redirect_state(state)

    assert checked.callback_success_url == success
    assert checked.callback_failure_url == failure


def test_a_state_another_key_signed_is_refused(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """Only a state signed with this deployment's key is followed."""
    url = SystemUrl("https://evil.onrender.com/steal")
    _, state = _plain_client(realm_codec_registry, "AAAA").get_authorisation_url(
        url, url, url
    )

    with pytest.raises(InputValidationError, match="not ours"):
        _plain_client(realm_codec_registry, "BBBB").check_redirect_state(state)


_TOKEN_URL = "https://appleid.apple.com/auth/token"  # nosec B105
_REVOKE_URL = "https://appleid.apple.com/auth/revoke"
_REFRESH_KEY = Fernet.generate_key().decode()
_SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_EC_PEM = (
    ec.generate_private_key(ec.SECP256R1())
    .private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    .decode()
)


class _Jwks:
    """Apple's keys, as a JWKS client finds them: one signing key for every token."""

    made: ClassVar[list[str]] = []
    key: ClassVar[object] = _SIGNING_KEY.public_key()

    def __init__(self, uri: str) -> None:
        _Jwks.made.append(uri)

    def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
        return SimpleNamespace(key=_Jwks.key)


@pytest.fixture(autouse=True)
def _apple_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test reaches Apple for its keys."""
    _Jwks.made = []
    _Jwks.key = _SIGNING_KEY.public_key()
    monkeypatch.setattr(oauth_client, "PyJWKClient", _Jwks)
    monkeypatch.setattr(oauth_client, "_cached_jwks_client", None)


def _id_token(audience: str = _SERVICES_ID) -> str:
    return jwt.encode(
        {
            "iss": "https://appleid.apple.com",
            "aud": audience,
            "sub": "001234.abcd",
            "email": "ada@example.com",
            "email_verified": True,
            "exp": int(time.time()) + 600,
        },
        _SIGNING_KEY,
        algorithm="RS256",
    )


_Answer = Callable[[str, dict[str, list[str]]], httpx2.Response]


def _client(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
    answer: _Answer,
    *,
    native: bool = True,
    seen: list[tuple[str, dict[str, list[str]]]] | None = None,
) -> AppleOauthClient:
    """A client whose requests Apple answers with `answer`, given the URL and form."""

    def handle(request: httpx2.Request) -> httpx2.Response:
        form = parse_qs(request.content.decode())
        if seen is not None:
            seen.append((str(request.url), form))
        return answer(str(request.url), form)

    return AppleOauthClient(
        team_id=_TEAM_ID,
        key_id=_KEY_ID,
        services_id=_SERVICES_ID,
        private_key_pem=_EC_PEM,
        refresh_token_encryption_key=_REFRESH_KEY,
        realm_codec_registry=realm_codec_registry,
        native_client_id=_NATIVE_CLIENT_ID if native else None,
        transport=httpx2.MockTransport(handle),
    )


def _tokens(audience: str = _SERVICES_ID, **extra: object) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "access_token": "access",  # nosec B105 - not a real secret
            "token_type": "Bearer",  # nosec B105 - not a real secret
            "id_token": _id_token(audience),
            **extra,
        },
    )


def _refresh_token(plain: str = "refresh") -> AppleRefreshTokenEncrypted:
    return AppleRefreshTokenEncrypted.from_plain(
        AppleRefreshTokenPlain(plain), _REFRESH_KEY
    )


def _plain(token: AppleRefreshTokenEncrypted | None) -> str | None:
    return None if token is None else token.to_plain(_REFRESH_KEY).token_raw


async def test_a_code_is_exchanged_for_who_signed_in(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The ID token names the user, and the refresh token is kept encrypted."""
    seen: list[tuple[str, dict[str, list[str]]]] = []
    client = _client(
        realm_codec_registry,
        lambda url, form: _tokens(
            refresh_token="refresh"
        ),  # nosec B106 - not a real secret
        seen=seen,
    )

    info = await client.get_user_info(
        "the-code", SystemUrl("https://app.example.com/ready"), None
    )

    assert (info.apple_subject_id.the_value, info.email_address.the_address) == (
        "001234.abcd",
        "ada@example.com",
    )
    assert _plain(info.encrypted_refresh_token) == "refresh"
    [(url, form)] = seen
    assert url == _TOKEN_URL
    assert form["code"] == ["the-code"]
    assert form["client_id"] == [_SERVICES_ID]
    assert form["redirect_uri"] == ["https://app.example.com/ready"]


async def test_a_code_from_the_app_is_for_the_app(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """It is exchanged as the bundle id, with no redirect, and its token names it."""
    seen: list[tuple[str, dict[str, list[str]]]] = []
    client = _client(
        realm_codec_registry,
        lambda url, form: _tokens(audience=_NATIVE_CLIENT_ID),
        seen=seen,
    )

    info = await client.get_user_info_from_native_code("the-code", None)

    assert info.encrypted_refresh_token is None
    [(_, form)] = seen
    assert form["client_id"] == [_NATIVE_CLIENT_ID]
    assert "redirect_uri" not in form


async def test_an_answer_with_no_id_token_is_refused(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """What Apple sent must be a token response."""
    client = _client(
        realm_codec_registry,
        lambda url, form: httpx2.Response(
            200,
            json={
                "access_token": "a",
                "token_type": "Bearer",
            },  # nosec B105 - not a real secret
        ),
    )

    with pytest.raises(InputValidationError):
        await client.get_user_info(
            "the-code", SystemUrl("https://app.example.com/ready"), None
        )


async def test_apple_keys_are_fetched_again_when_they_changed(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """A token the cached keys do not check is checked with Apple's keys of now."""
    client = _client(realm_codec_registry, lambda url, form: _tokens())
    stale = _Jwks("stale")
    _Jwks.key = rsa.generate_private_key(65537, 2048).public_key()
    oauth_client._cached_jwks_client = cast(PyJWKClient, stale)

    def rotate(token: str) -> SimpleNamespace:
        _Jwks.key = _SIGNING_KEY.public_key()
        raise jwt.InvalidSignatureError("rotated")

    stale.get_signing_key_from_jwt = rotate  # type: ignore[method-assign]

    info = await client.get_user_info(
        "the-code", SystemUrl("https://app.example.com/ready"), None
    )

    assert info.apple_subject_id.the_value == "001234.abcd"
    assert _Jwks.made == ["stale", "https://appleid.apple.com/auth/keys"]


def _refresh_answer(**by_client: httpx2.Response) -> _Answer:
    def answer(url: str, form: dict[str, list[str]]) -> httpx2.Response:
        return by_client[form["client_id"][0].replace(".", "_")]

    return answer


_WEB = _SERVICES_ID.replace(".", "_")
_APP = _NATIVE_CLIENT_ID.replace(".", "_")
_GRANT_REVOKED = httpx2.Response(400, json={"error": "invalid_grant"})


async def test_a_refresh_token_apple_still_takes_is_kept_or_rotated(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """When Apple sends a new refresh token, that is the one to keep.

    When it sends none, the OAuth client hands back the one it was given.
    """
    rotating = _client(
        realm_codec_registry,
        _refresh_answer(
            **{_WEB: _tokens(refresh_token="rotated")}  # nosec B106 - not a real secret
        ),  # nosec B106 - not a real secret
    )
    keeping = _client(realm_codec_registry, _refresh_answer(**{_WEB: _tokens()}))
    emptying = _client(
        realm_codec_registry,
        _refresh_answer(
            **{_WEB: _tokens(refresh_token="")}  # nosec B106 - not a real secret
        ),  # nosec B106 - not a real secret
    )

    assert _plain(await rotating.validate_refresh_token(_refresh_token())) == "rotated"
    assert _plain(await keeping.validate_refresh_token(_refresh_token())) == "refresh"
    assert await emptying.validate_refresh_token(_refresh_token()) is None


async def test_a_refresh_token_of_the_app_is_tried_as_the_app(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The web client does not know it, so the bundle id is asked next."""
    client = _client(
        realm_codec_registry,
        _refresh_answer(
            **{
                _WEB: _GRANT_REVOKED,
                _APP: _tokens(
                    refresh_token="rotated"
                ),  # nosec B106 - not a real secret
            }  # nosec B106 - not a real secret
        ),
    )

    assert _plain(await client.validate_refresh_token(_refresh_token())) == "rotated"


async def test_a_refresh_token_no_client_takes_is_revoked(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The user took Sign in with Apple away from the app."""
    client = _client(
        realm_codec_registry,
        _refresh_answer(**{_WEB: _GRANT_REVOKED, _APP: _GRANT_REVOKED}),
    )

    with pytest.raises(AppleRefreshTokenRevokedError):
        await client.validate_refresh_token(_refresh_token())


async def test_any_other_refusal_of_a_refresh_token_is_an_error(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """Only a refused grant means the token was revoked."""
    client = _client(
        realm_codec_registry,
        _refresh_answer(
            **{_WEB: httpx2.Response(400, json={"error": "invalid_client"})}
        ),
    )

    with pytest.raises(OAuthError):
        await client.validate_refresh_token(_refresh_token())


async def test_revoking_asks_each_client_until_one_takes_it(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The web client first, then the app's."""
    seen: list[tuple[str, dict[str, list[str]]]] = []
    client = _client(
        realm_codec_registry,
        lambda url, form: httpx2.Response(
            200 if form["client_id"] == [_NATIVE_CLIENT_ID] else 400
        ),
        seen=seen,
    )

    await client.revoke_refresh_token(_refresh_token())

    assert [(url, form["client_id"], form["token"]) for url, form in seen] == [
        (_REVOKE_URL, [_SERVICES_ID], ["refresh"]),
        (_REVOKE_URL, [_NATIVE_CLIENT_ID], ["refresh"]),
    ]


async def test_revoking_fails_when_no_client_takes_it(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """With the status Apple answered."""
    client = _client(
        realm_codec_registry, lambda url, form: httpx2.Response(400), native=False
    )

    with pytest.raises(InputValidationError, match="status 400"):
        await client.revoke_refresh_token(_refresh_token())


async def test_a_cleared_refresh_token_is_not_sent_to_apple(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """There is nothing left to revoke."""
    seen: list[tuple[str, dict[str, list[str]]]] = []
    client = _client(
        realm_codec_registry, lambda url, form: httpx2.Response(500), seen=seen
    )

    await client.revoke_refresh_token(client.cleared_refresh_token())

    assert seen == []


async def test_closing_closes_each_client(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """Both the web and the app's."""
    client = _client(realm_codec_registry, lambda url, form: httpx2.Response(200))

    await client.close()

    assert all(cast(httpx2.AsyncClient, c).is_closed for c in client._clients.values())


def test_a_client_secret_near_its_end_is_made_again(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """Apple would refuse one that ends while in flight."""
    client = _client(realm_codec_registry, lambda url, form: httpx2.Response(200))
    client._cached_client_secrets[_SERVICES_ID] = ("old", int(time.time()) + 30)

    assert client._client_secret(_SERVICES_ID) != "old"


@pytest.mark.parametrize(
    ("pem", "error"),
    [
        ("AAAA", "not a valid PEM"),
        (
            rsa.generate_private_key(65537, 2048)
            .private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
            .decode(),
            "must be an EC private key",
        ),
    ],
    ids=["not-a-pem", "an-rsa-key"],
)
def test_only_an_ec_key_signs_the_client_secret(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry, pem: str, error: str
) -> None:
    """Apple's keys for Sign in with Apple are ES256 ones."""
    with pytest.raises(InputValidationError, match=error):
        _plain_client(realm_codec_registry, pem)._client_secret(_SERVICES_ID)


def test_a_state_signed_by_us_that_says_nothing_is_refused(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The signature checks out, but there are no callbacks in it."""
    client = _plain_client(realm_codec_registry, "AAAA")
    state = sign_oauth_redirect_state("not a state", client._redirect_state_secret())

    with pytest.raises(InputValidationError, match="invalid"):
        client.check_redirect_state(state)
