"""Sends nudges to browsers, through their push services."""

import json
import logging
from typing import Final
from urllib.parse import urlsplit

import httpx
import jwt
from jupiter.core.notifications.impl.web_push_encryption import encrypt_web_push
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
                        content=encrypt_web_push(content, subscription),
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
