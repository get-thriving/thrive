"""Tests for private keys as they come out of environment variables."""

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)
from jupiter.core.common.private_key_pem import normalized_private_key_pem

_PEM = (
    ec.derive_private_key(20260615, ec.SECP256R1())
    .private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    .decode()
)


@pytest.mark.parametrize(
    "mangled",
    [
        _PEM,
        f'"{_PEM}"',
        _PEM.replace("\n", "\\n"),
        _PEM.replace("\n", "\r\n"),
        _PEM.replace("\n", " "),
        "".join(_PEM.splitlines()[1:-1]),
    ],
)
def test_a_key_is_put_back_together(mangled: str) -> None:
    """However the environment had it."""
    assert normalized_private_key_pem(mangled) == _PEM
