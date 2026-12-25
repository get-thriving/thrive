"""Signing the state an OAuth sign in carries through the hosted ready route.

Google and Apple send the user back to one ready route on the hosted WebUI, and
that route sends them on, with the code, to the callback the state names. The
state comes back in the request, so whoever starts a sign in can write any
callback into it: only one this WebAPI signed may be followed. See ADR 0028.
"""

import base64
import hashlib
import hmac
from typing import Final

_KEY_PURPOSE: Final[bytes] = b"thrive/oauth-redirect-state/v1"
_SEPARATOR: Final[str] = "."


def _key(secret: str) -> bytes:
    # A key of its own, so the signature tells nothing about the secret.
    return hmac.new(secret.encode(), _KEY_PURPOSE, hashlib.sha256).digest()


def _signature(payload: str, secret: str) -> str:
    digest = hmac.new(_key(secret), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def sign_oauth_redirect_state(payload: str, secret: str) -> str:
    """The payload with its signature, as the state to send to the provider."""
    if _SEPARATOR in payload:
        raise ValueError("The payload must be base64url, without dots")
    return f"{payload}{_SEPARATOR}{_signature(payload, secret)}"


def verified_oauth_redirect_state(state: str, secret: str) -> str | None:
    """The payload of a state this secret signed, or None for any other."""
    payload, separator, signature = state.rpartition(_SEPARATOR)
    if separator == "" or payload == "":
        return None
    if not hmac.compare_digest(signature, _signature(payload, secret)):
        return None
    return payload
