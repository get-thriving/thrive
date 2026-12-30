"""Sends nudges to browsers, through their push services."""

import json
import logging
import os
from typing import Final
from urllib.parse import urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.web_push_subscription import WebPushSubscription
from jupiter.framework.errors import InputValidationError
from jupiter.framework.time_provider import TimeProvider

LOGGER = logging.getLogger(__name__)

_TIMEOUT: Final[httpx.Timeout] = httpx.Timeout(10.0)

# How long what we sign is good for. A push service takes a day at most.
_SIGNED_FOR_SECONDS: Final[int] = 12 * 3600
# What a push service has to take, less what the encryption adds.
_MAX_BYTES: Final[int] = 3993
_SALT_LENGTH: Final[int] = 16
# A push is one record, so any size above what a push service takes will do.
_RECORD_SIZE: Final[int] = 4096
# What ends the last record.
_LAST_RECORD: Final[bytes] = b"\x02"


class WebPush:
    """Sends nudges to browsers, through their push services.

    The service worker of the web UI (`service-worker.js`) reads what is sent here.
    """

    _key: Final[WebPushKey]
    _contact: Final[str]
    _time_provider: Final[TimeProvider]
    _transport: Final[httpx.AsyncBaseTransport | None]

    def __init__(
        self,
        key: WebPushKey,
        contact: str,
        time_provider: TimeProvider,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Constructor."""
        self._key = key
        self._contact = contact
        self._time_provider = time_provider
        self._transport = transport

    @property
    def public_key(self) -> str:
        """What a browser subscribes with."""
        return self._key.public_key_base64url

    async def send(self, target: str, notification: Notification) -> PushAnswer:
        """Send a nudge to a browser."""
        try:
            subscription = WebPushSubscription.from_json(target)
        except InputValidationError:
            # It was fine when we took it, so it is of a service we stopped knowing.
            return PushAnswer.DEVICE_GONE

        now = int(self._time_provider.get_current_time().the_ts.timestamp())
        seconds_left = int(notification.expires_at.the_ts.timestamp()) - now
        content = json.dumps(
            {
                "title": notification.title,
                "text": notification.text,
                "path": str(notification.path),
            },
            ensure_ascii=False,
        ).encode()

        # What can go wrong is logged without the address, which is in most errors.
        host = urlsplit(subscription.endpoint).hostname
        try:
            # Straight on the transport: a client logs every address it calls, and
            # Sentry takes note of it too, and here the address is a secret.
            async with self._transport or httpx.AsyncHTTPTransport() as transport:
                response = await transport.handle_async_request(
                    httpx.Request(
                        "POST",
                        subscription.endpoint,
                        content=self._encrypt(content, subscription),
                        headers={
                            "Authorization": self._authorization(subscription, now),
                            "Content-Encoding": "aes128gcm",
                            "Content-Type": "application/octet-stream",
                            # Past this the push service drops it.
                            "TTL": str(max(seconds_left, 0)),
                            # It is about tonight, so a phone that sleeps is woken up.
                            "Urgency": "high",
                        },
                        extensions={"timeout": _TIMEOUT.as_dict()},
                    )
                )
                await response.aclose()
        except httpx.HTTPError as err:
            LOGGER.warning("Could not reach %s: %s", host, type(err).__name__)
            return PushAnswer.TRY_AGAIN

        if response.is_success:
            return PushAnswer.SENT
        if response.status_code in (404, 410):
            return PushAnswer.DEVICE_GONE
        if response.status_code == 429 or response.is_server_error:
            LOGGER.warning("%s answered a push with %d", host, response.status_code)
        else:
            # It refuses how we ask, which is ours to fix.
            LOGGER.error("%s refused a push with %d", host, response.status_code)
        return PushAnswer.TRY_AGAIN

    def _authorization(self, subscription: WebPushSubscription, now: int) -> str:
        """Who we are, signed for the push service (RFC 8292)."""
        parts = urlsplit(subscription.endpoint)
        token = jwt.encode(
            {
                "aud": f"{parts.scheme}://{parts.netloc}",
                "exp": now + _SIGNED_FOR_SECONDS,
                "sub": self._contact,
            },
            self._key.private_key_pem,
            algorithm="ES256",
        )
        return f"vapid t={token}, k={self._key.public_key_base64url}"

    @staticmethod
    def _encrypt(content: bytes, subscription: WebPushSubscription) -> bytes:
        """Encrypt what goes to a browser, so that only it can read it.

        This is RFC 8291, in the `aes128gcm` coding of RFC 8188. The salt and the key are
        made anew for each push.
        """
        if len(content) > _MAX_BYTES:
            raise Exception(f"A web push can't be longer than {_MAX_BYTES} bytes")
        salt = os.urandom(_SALT_LENGTH)
        sender_key = ec.generate_private_key(ec.SECP256R1())
        sender_public_key = sender_key.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )

        def derive(secret: bytes, *, salt: bytes, info: bytes, length: int) -> bytes:
            return HKDF(
                algorithm=hashes.SHA256(), length=length, salt=salt, info=info
            ).derive(secret)

        shared_secret = sender_key.exchange(
            ec.ECDH(),
            ec.EllipticCurvePublicKey.from_encoded_point(
                ec.SECP256R1(), subscription.public_key
            ),
        )
        key_material = derive(
            shared_secret,
            salt=subscription.auth_secret,
            info=b"WebPush: info\x00" + subscription.public_key + sender_public_key,
            length=32,
        )
        key = derive(
            key_material, salt=salt, info=b"Content-Encoding: aes128gcm\x00", length=16
        )
        nonce = derive(
            key_material, salt=salt, info=b"Content-Encoding: nonce\x00", length=12
        )
        return (
            salt
            + _RECORD_SIZE.to_bytes(4, "big")
            + len(sender_public_key).to_bytes(1, "big")
            + sender_public_key
            + AESGCM(key).encrypt(nonce, content + _LAST_RECORD, None)
        )
