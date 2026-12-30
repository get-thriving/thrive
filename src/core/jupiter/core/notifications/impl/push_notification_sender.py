"""A sender that reaches a device through the channel of its address."""

import json
import logging
import os
from typing import Final, assert_never
from urllib.parse import urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel
from jupiter.core.notifications.web_push_subscription import WebPushSubscription
from jupiter.framework.errors import InputValidationError
from jupiter.framework.time_provider import TimeProvider

LOGGER = logging.getLogger(__name__)

_TIMEOUT: Final[httpx.Timeout] = httpx.Timeout(10.0)

# How long what we sign is good for. A push service takes a day at most.
_WEB_PUSH_SIGNED_FOR_SECONDS: Final[int] = 12 * 3600
# What a push service has to take, less what the encryption adds.
_WEB_PUSH_MAX_BYTES: Final[int] = 3993
_WEB_PUSH_SALT_LENGTH: Final[int] = 16
# A push is one record, so any size above what a push service takes will do.
_WEB_PUSH_RECORD_SIZE: Final[int] = 4096
# What ends the last record.
_WEB_PUSH_LAST_RECORD: Final[bytes] = b"\x02"


class PushNotificationSender(NotificationSender):
    """Sends a nudge through the channel of the address it is for.

    A browser is reached through the push service it names. The service worker of the web
    UI (`service-worker.js`) reads what is sent to it here.
    """

    _web_push_key: Final[WebPushKey]
    _web_push_contact: Final[str]
    _time_provider: Final[TimeProvider]
    _transport: Final[httpx.AsyncBaseTransport | None]

    def __init__(
        self,
        web_push_key: WebPushKey,
        web_push_contact: str,
        time_provider: TimeProvider,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Constructor."""
        self._web_push_key = web_push_key
        self._web_push_contact = web_push_contact
        self._time_provider = time_provider
        self._transport = transport

    @property
    def web_push_public_key(self) -> str | None:
        """What a browser subscribes with."""
        return self._web_push_key.public_key_base64url

    async def send(
        self, address: PushAddress, notification: Notification
    ) -> PushAnswer:
        """Send a nudge, and say what came of it."""
        if address.channel == PushChannel.WEB_PUSH:
            return await self._send_web_push(address.target, notification)
        else:
            assert_never(address.channel)

    async def _send_web_push(
        self, target: str, notification: Notification
    ) -> PushAnswer:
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
                        content=self._encrypt_web_push(content, subscription),
                        headers={
                            "Authorization": self._sign_web_push(subscription, now),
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

    def _sign_web_push(self, subscription: WebPushSubscription, now: int) -> str:
        """Who we are, signed for the push service (RFC 8292)."""
        parts = urlsplit(subscription.endpoint)
        token = jwt.encode(
            {
                "aud": f"{parts.scheme}://{parts.netloc}",
                "exp": now + _WEB_PUSH_SIGNED_FOR_SECONDS,
                "sub": self._web_push_contact,
            },
            self._web_push_key.private_key_pem,
            algorithm="ES256",
        )
        return f"vapid t={token}, k={self._web_push_key.public_key_base64url}"

    @staticmethod
    def _encrypt_web_push(content: bytes, subscription: WebPushSubscription) -> bytes:
        """Encrypt what goes to a browser, so that only it can read it.

        This is RFC 8291, in the `aes128gcm` coding of RFC 8188. The salt and the key are
        made anew for each push.
        """
        if len(content) > _WEB_PUSH_MAX_BYTES:
            raise Exception(
                f"A web push can't be longer than {_WEB_PUSH_MAX_BYTES} bytes"
            )
        salt = os.urandom(_WEB_PUSH_SALT_LENGTH)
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
            + _WEB_PUSH_RECORD_SIZE.to_bytes(4, "big")
            + len(sender_public_key).to_bytes(1, "big")
            + sender_public_key
            + AESGCM(key).encrypt(nonce, content + _WEB_PUSH_LAST_RECORD, None)
        )
