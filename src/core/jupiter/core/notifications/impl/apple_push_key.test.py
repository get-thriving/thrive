"""Tests for the key that signs what we send to Apple."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519
from jupiter.core.notifications.impl.apple_push_key import ApplePushKey
from jupiter.core.notifications.testing.keys import AN_APPLE_KEY, pem_of


def test_it_is_read_from_the_file_apple_gives() -> None:
    """Also with its line breaks written out, as in an environment variable."""
    raw = pem_of(AN_APPLE_KEY).replace("\n", "\\n")

    key = ApplePushKey.from_pem("TEAM", "KEY", raw)

    assert (key.team_id, key.key_id) == ("TEAM", "KEY")
    assert key.private_key.private_numbers() == AN_APPLE_KEY.private_numbers()
    assert "private_key" not in repr(key)


@pytest.mark.parametrize(
    "raw",
    ["", "junk", pem_of(ed25519.Ed25519PrivateKey.generate())],
    ids=["nothing", "junk", "another-kind"],
)
def test_what_is_no_such_key_is_refused(raw: str) -> None:
    """Another kind of key too."""
    with pytest.raises(ValueError, match="The Apple push key is not"):
        ApplePushKey.from_pem("TEAM", "KEY", raw)
