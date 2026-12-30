"""Keys for the tests of what we send, which open nothing."""

from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)

AN_APPLE_KEY = ec.derive_private_key(20260615, ec.SECP256R1())
A_FIREBASE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def pem_of(key: PrivateKeyTypes) -> str:
    """A private key as it is in a file."""
    return key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()


def a_firebase_account(**overrides: object) -> dict[str, object]:
    """What Google gives for the account that sends to Android."""
    return {
        "type": "service_account",
        "project_id": "a-project",
        "client_email": "push@a-project.test",
        "private_key": pem_of(A_FIREBASE_KEY),
        **overrides,
    }
