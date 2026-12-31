"""Sends nudges to Android devices, through Firebase."""

import json
import logging
from typing import Final
from urllib.parse import urlencode

import httpx
import jwt
from jupiter.core.notifications.impl.firebase_account import FirebaseAccount
from jupiter.core.notifications.impl.post_push import post_push
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.framework.time_provider import TimeProvider

LOGGER = logging.getLogger(__name__)

_TOKEN_URL: Final[str] = "https://oauth2.googleapis.com/token"  # nosec B105
_SCOPE: Final[str] = "https://www.googleapis.com/auth/firebase.messaging"
_GRANT_TYPE: Final[str] = "urn:ietf:params:oauth:grant-type:jwt-bearer"
_SIGNED_FOR_SECONDS: Final[int] = 3600
# A pass is let go of this long before it ends, so that none ends on the way.
_RENEW_BEFORE_SECONDS: Final[int] = 60
# The app makes a channel with this id (`native-push.ts`), which is what people see,
# and can turn off, in the settings of the phone.
_ANDROID_CHANNEL_ID: Final[str] = "nudges"


class FirebasePush:
    """Sends nudges to Android devices, through Firebase (FCM)."""

    _account: Final[FirebaseAccount]
    _time_provider: Final[TimeProvider]
    _transport: Final[httpx.AsyncBaseTransport | None]
    # What Google lets us in with for an hour, and until when.
    _pass: tuple[str, int] | None

    def __init__(
        self,
        account: FirebaseAccount,
        time_provider: TimeProvider,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Constructor."""
        self._account = account
        self._time_provider = time_provider
        self._transport = transport
        self._pass = None

    async def send(self, token: str, notification: Notification) -> PushAnswer:
        """Send a nudge to an Android phone or tablet."""
        now = self._now()
        seconds_left = int(notification.expires_at.the_ts.timestamp()) - now
        content = json.dumps(
            {
                "message": {
                    "token": token,
                    "notification": {
                        "title": notification.title,
                        "body": notification.text,
                    },
                    # What the app opens on a tap.
                    "data": {"path": str(notification.path)},
                    "android": {
                        # Past this Google drops it.
                        "ttl": f"{max(seconds_left, 0)}s",
                        # It is about tonight, so a phone that sleeps is woken up.
                        "priority": "HIGH",
                        "notification": {"channel_id": _ANDROID_CHANNEL_ID},
                    },
                }
            },
            ensure_ascii=False,
        ).encode()

        try:
            access_token = await self._access_token(now)
            if access_token is None:
                return PushAnswer.TRY_AGAIN
            response = await self._post(
                "https://fcm.googleapis.com/v1/projects/"
                f"{self._account.project_id}/messages:send",
                {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                content,
            )
        except httpx.HTTPError as err:
            LOGGER.warning("Could not reach Firebase: %s", type(err).__name__)
            return PushAnswer.TRY_AGAIN

        if response.is_success:
            return PushAnswer.SENT
        reasons = self._reasons_of(response)
        if "UNREGISTERED" in reasons or "message.token" in reasons:
            return PushAnswer.DEVICE_GONE
        if response.status_code == 429 or response.is_server_error:
            LOGGER.warning(
                "Firebase answered a push with %d: %s", response.status_code, reasons
            )
        else:
            # It refuses how we ask, which is ours to fix.
            LOGGER.error(
                "Firebase refused a push with %d: %s", response.status_code, reasons
            )
        return PushAnswer.TRY_AGAIN

    async def _access_token(self, now: int) -> str | None:
        """What Google lets us in with, for as long as it is good, or None if it won't."""
        if self._pass is not None and now < self._pass[1]:
            return self._pass[0]

        assertion = jwt.encode(
            {
                "iss": self._account.email,
                "scope": _SCOPE,
                "aud": _TOKEN_URL,
                "iat": now,
                "exp": now + _SIGNED_FOR_SECONDS,
            },
            self._account.private_key,
            algorithm="RS256",
        )
        response = await self._post(
            _TOKEN_URL,
            {"Content-Type": "application/x-www-form-urlencoded"},
            urlencode({"grant_type": _GRANT_TYPE, "assertion": assertion}).encode(),
        )
        if not response.is_success:
            LOGGER.error("Google did not let us in, with %d", response.status_code)
            return None
        granted = response.json()
        access_token = str(granted["access_token"])
        self._pass = (
            access_token,
            now + int(granted["expires_in"]) - _RENEW_BEFORE_SECONDS,
        )
        return access_token

    async def _post(
        self, url: str, headers: dict[str, str], content: bytes
    ) -> httpx.Response:
        return await post_push(
            self._transport or httpx.AsyncHTTPTransport(),
            url,
            headers=headers,
            content=content,
        )

    def _now(self) -> int:
        return int(self._time_provider.get_current_time().the_ts.timestamp())

    @staticmethod
    def _reasons_of(response: httpx.Response) -> list[str]:
        """Why Firebase refused: its error code, and the fields it didn't like."""
        try:
            reasons = []
            for detail in response.json()["error"]["details"]:
                if "errorCode" in detail:
                    reasons.append(str(detail["errorCode"]))
                for violation in detail.get("fieldViolations", []):
                    reasons.append(str(violation["field"]))
            return reasons
        except (ValueError, KeyError, TypeError, AttributeError):
            return []
