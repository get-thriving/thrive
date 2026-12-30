"""Sends nudges to iPhones and iPads, through Apple's push service."""

import json
import logging
from typing import Final

import httpx
import jwt
from jupiter.core.notifications.impl.apple_push_key import ApplePushKey
from jupiter.core.notifications.impl.post_push import post_push
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.framework.time_provider import TimeProvider

LOGGER = logging.getLogger(__name__)

_HOST: Final[str] = "api.push.apple.com"
# Where the apps we build on our own machines are registered.
_SANDBOX_HOST: Final[str] = "api.sandbox.push.apple.com"
# Apple takes what we sign for an hour, and minds a new one within 20 minutes. So all
# that send sign for the same half hour, however often they start.
_SIGNED_EVERY_SECONDS: Final[int] = 30 * 60


class ApplePush:
    """Sends nudges to iPhones and iPads, through Apple's push service (APNs)."""

    _key: Final[ApplePushKey]
    _bundle_id: Final[str]
    _host: Final[str]
    _time_provider: Final[TimeProvider]
    _transport: Final[httpx.AsyncBaseTransport | None]
    _signed: tuple[int, str] | None

    def __init__(
        self,
        key: ApplePushKey,
        bundle_id: str,
        time_provider: TimeProvider,
        *,
        is_sandbox: bool = False,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Constructor."""
        self._key = key
        self._bundle_id = bundle_id
        self._host = _SANDBOX_HOST if is_sandbox else _HOST
        self._time_provider = time_provider
        self._transport = transport
        self._signed = None

    async def send(self, device_token: str, notification: Notification) -> PushAnswer:
        """Send a nudge to an iPhone or an iPad."""
        content = json.dumps(
            {
                "aps": {
                    "alert": {"title": notification.title, "body": notification.text},
                    "sound": "default",
                },
                # What the app opens on a tap.
                "path": str(notification.path),
            },
            ensure_ascii=False,
        ).encode()

        try:
            response = await post_push(
                # Apple speaks nothing but HTTP/2.
                self._transport or httpx.AsyncHTTPTransport(http1=False, http2=True),
                f"https://{self._host}/3/device/{device_token}",
                headers={
                    "authorization": f"bearer {self._authorization()}",
                    "apns-topic": self._bundle_id,
                    "apns-push-type": "alert",
                    "apns-priority": "10",
                    # Past this Apple drops it.
                    "apns-expiration": str(
                        int(notification.expires_at.the_ts.timestamp())
                    ),
                },
                content=content,
            )
        except httpx.HTTPError as err:
            LOGGER.warning("Could not reach %s: %s", self._host, type(err).__name__)
            return PushAnswer.TRY_AGAIN

        if response.is_success:
            return PushAnswer.SENT
        reason = self._reason_of(response)
        # The second is also of an app from the other of Apple's two services.
        if response.status_code == 410 or reason == "BadDeviceToken":
            return PushAnswer.DEVICE_GONE
        if response.status_code == 429 or response.is_server_error:
            LOGGER.warning(
                "Apple answered a push with %d: %s", response.status_code, reason
            )
        else:
            # It refuses how we ask, which is ours to fix.
            LOGGER.error(
                "Apple refused a push with %d: %s", response.status_code, reason
            )
        return PushAnswer.TRY_AGAIN

    def _authorization(self) -> str:
        """Who we are, signed for Apple."""
        now = int(self._time_provider.get_current_time().the_ts.timestamp())
        issued_at = now - now % _SIGNED_EVERY_SECONDS
        if self._signed is None or self._signed[0] != issued_at:
            token = jwt.encode(
                {"iss": self._key.team_id, "iat": issued_at},
                self._key.private_key,
                algorithm="ES256",
                headers={"kid": self._key.key_id},
            )
            self._signed = (issued_at, token)
        return self._signed[1]

    @staticmethod
    def _reason_of(response: httpx.Response) -> str:
        try:
            return str(response.json()["reason"])
        except (ValueError, KeyError, TypeError):
            return "no reason given"
