"""Tests for an API key as its user holds it, with its secret."""

import pytest
from jupiter.core.env import Env
from jupiter.core.machine_access.key_secret_plain import KeySecretPlain
from jupiter.core.machine_access.sub.api_key.api_key_external import APIKeyExternal
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmDecodingError, WebRealm

_SECRET = KeySecretPlain("0123456789abcdef0123456789abcdef")
_TEXT = "ak_local_42.0123456789abcdef0123456789abcdef"


def test_a_key_is_written_with_its_env_id_and_secret() -> None:
    """Behind its prefix."""
    key = APIKeyExternal(Env.LOCAL, EntityId("42"), _SECRET)

    assert encoded_in(key, WebRealm) == _TEXT


def test_a_key_is_read_back() -> None:
    """Every part of it."""
    key = decoded_in(APIKeyExternal, _TEXT, WebRealm)

    assert (key.env, key.ref_id, key.secret) == (Env.LOCAL, EntityId("42"), _SECRET)


@pytest.mark.parametrize(
    "text",
    [
        42,
        "ak_local",
        "mk_local_42.0123456789abcdef0123456789abcdef",
        "ak_moon_42.0123456789abcdef0123456789abcdef",
        "ak_local_42",
        "ak_local_42.0123.4567",
        "ak_local_42_0123456789abcdef0123456789abcdef",
    ],
)
def test_what_is_not_a_key_is_not_read(text: object) -> None:
    """Not text, the wrong prefix or env, or no secret."""
    with pytest.raises(RealmDecodingError):
        decoded_in(APIKeyExternal, text, WebRealm)  # type: ignore[arg-type]
