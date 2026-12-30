"""Encrypt a web push, so that only the browser it is for can read it."""

import os
from typing import Final

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from jupiter.core.notifications.web_push_subscription import WebPushSubscription

_SALT_LENGTH: Final[int] = 16
# A push is one record, so any size above what a push service takes will do.
_RECORD_SIZE: Final[int] = 4096
# What ends the last record.
_LAST_RECORD: Final[bytes] = b"\x02"

# What a push service has to take, less what the encryption adds.
MAX_WEB_PUSH_BYTES: Final[int] = 3993


def encrypt_web_push(
    content: bytes,
    subscription: WebPushSubscription,
    *,
    salt: bytes | None = None,
    sender_key: ec.EllipticCurvePrivateKey | None = None,
) -> bytes:
    """Encrypt what goes to a browser: RFC 8291, in the `aes128gcm` coding of RFC 8188.

    The salt and the key are made anew for each push. They are only given by the tests,
    to get the example of the RFC.
    """
    if len(content) > MAX_WEB_PUSH_BYTES:
        raise Exception(f"A web push can't be longer than {MAX_WEB_PUSH_BYTES} bytes")
    salt = salt or os.urandom(_SALT_LENGTH)
    sender_key = sender_key or ec.generate_private_key(ec.SECP256R1())
    sender_public_key = uncompressed_point(sender_key.public_key())

    shared_secret = sender_key.exchange(
        ec.ECDH(),
        ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256R1(), subscription.public_key
        ),
    )
    key_material = _derive(
        shared_secret,
        salt=subscription.auth_secret,
        info=b"WebPush: info\x00" + subscription.public_key + sender_public_key,
        length=32,
    )
    key = _derive(
        key_material, salt=salt, info=b"Content-Encoding: aes128gcm\x00", length=16
    )
    nonce = _derive(
        key_material, salt=salt, info=b"Content-Encoding: nonce\x00", length=12
    )
    return (
        salt
        + _RECORD_SIZE.to_bytes(4, "big")
        + len(sender_public_key).to_bytes(1, "big")
        + sender_public_key
        + AESGCM(key).encrypt(nonce, content + _LAST_RECORD, None)
    )


def uncompressed_point(public_key: ec.EllipticCurvePublicKey) -> bytes:
    """A public key as browsers and push services write it."""
    return public_key.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )


def _derive(secret: bytes, *, salt: bytes, info: bytes, length: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(
        secret
    )
