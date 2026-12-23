"""Tests for the Apple OAuth client."""

import asyncio

import jupiter.core
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from jupiter.core.auth.sub.apple.oauth_client import AppleOauthClient
from jupiter.core.common.system_url import SystemUrl
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry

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
