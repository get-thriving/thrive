"""One delivery of a webhook, as it arrived."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class WebhookDelivery:
    """One delivery of a webhook, as it arrived.

    The body is the exact bytes that were sent, as signatures are over those, and
    nothing here has been read from it or checked. The names of the headers are
    lowercase.
    """

    payload: bytes
    headers: Mapping[str, str]
