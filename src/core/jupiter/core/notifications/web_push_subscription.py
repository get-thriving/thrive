"""What a browser gives us to push to it."""

import base64
import binascii
import json
from typing import Final
from urllib.parse import urlsplit

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import only_in_realm
from jupiter.framework.value import SecretValue, secret_value

# The push services of the browsers. The address is a URL that a client gives us and
# that our servers then call, so any other one is refused. A name with a leading dot is
# any host under it, and the rest are whole names.
_PUSH_SERVICE_HOSTS: Final[tuple[str, ...]] = (
    # Chrome, and most of what is built on it.
    "fcm.googleapis.com",
    # Firefox.
    ".push.services.mozilla.com",
    # Safari, and Thrive on the Home Screen of an iPhone.
    ".push.apple.com",
    # Edge.
    ".notify.windows.com",
)
_MAX_ENDPOINT_LENGTH: Final[int] = 2048
_PUBLIC_KEY_LENGTH: Final[int] = 65
_AUTH_SECRET_LENGTH: Final[int] = 16


@secret_value
@only_in_realm()
class WebPushSubscription(SecretValue):
    """What a browser gives us to push to it: `PushSubscription.toJSON()`, checked.

    It is only ever stored or sent as the target of a `PushAddress`.
    """

    # Where to post. Whoever knows it can't push without our own key, but it is still
    # nobody's business.
    endpoint: str
    # The public key of the browser, and a secret it shares with us. What we send is
    # encrypted with both, so the push service can't read it.
    public_key: bytes
    auth_secret: bytes

    @staticmethod
    def from_json(raw: str) -> "WebPushSubscription":
        """Read one, and refuse what isn't for a push service we know."""
        try:
            subscription = json.loads(raw)
            endpoint = subscription["endpoint"]
            public_key = WebPushSubscription._from_base64url(
                subscription["keys"]["p256dh"]
            )
            auth_secret = WebPushSubscription._from_base64url(
                subscription["keys"]["auth"]
            )
        except (ValueError, KeyError, TypeError) as err:
            raise InputValidationError("This is not a web push subscription") from err
        if not isinstance(
            endpoint, str
        ) or not WebPushSubscription._is_of_a_push_service(endpoint):
            raise InputValidationError("This is not a push service we know")
        if len(public_key) != _PUBLIC_KEY_LENGTH or public_key[0] != 4:
            raise InputValidationError("The key of a web push subscription is wrong")
        if len(auth_secret) != _AUTH_SECRET_LENGTH:
            raise InputValidationError("The secret of a web push subscription is wrong")
        return WebPushSubscription(endpoint, public_key, auth_secret)

    def to_json(self) -> str:
        """Write it, always the same way, so that two of the same one are equal."""
        return json.dumps(
            {
                "endpoint": self.endpoint,
                "keys": {
                    "auth": self._to_base64url(self.auth_secret),
                    "p256dh": self._to_base64url(self.public_key),
                },
            }
        )

    @staticmethod
    def _is_of_a_push_service(endpoint: str) -> bool:
        if len(endpoint) > _MAX_ENDPOINT_LENGTH:
            return False
        try:
            parts = urlsplit(endpoint)
            port = parts.port
        except ValueError:
            return False
        host = parts.hostname or ""
        return (
            parts.scheme == "https"
            and port is None
            and parts.username is None
            and parts.password is None
            and any(
                host.endswith(known) if known.startswith(".") else host == known
                for known in _PUSH_SERVICE_HOSTS
            )
        )

    @staticmethod
    def _from_base64url(raw: str) -> bytes:
        # Browsers leave the padding out, which Python insists on.
        try:
            bare = raw.rstrip("=")
            padding = "=" * (-len(bare) % 4)
            return base64.b64decode(bare + padding, altchars=b"-_", validate=True)
        except (AttributeError, binascii.Error) as err:
            raise ValueError("Not base64url") from err

    @staticmethod
    def _to_base64url(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
