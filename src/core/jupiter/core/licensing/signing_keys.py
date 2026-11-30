"""Reading the keys licenses are signed with."""

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_pem_private_key,
)


def load_license_signing_key(private_key_pem: str) -> Ed25519PrivateKey:
    """Read an Ed25519 private key given in PEM. Fails if it is not one."""
    try:
        key = load_pem_private_key(private_key_pem.encode("utf-8"), password=None)
    except (ValueError, TypeError) as err:
        raise Exception("The license signing key is not a valid PEM key") from err
    if not isinstance(key, Ed25519PrivateKey):
        raise Exception("The license signing key has to be an Ed25519 key")
    return key


def public_key_pem_of(private_key_pem: str) -> str:
    """The public half of a signing key, in PEM."""
    return (
        load_license_signing_key(private_key_pem)
        .public_key()
        .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
        .decode("utf-8")
    )
