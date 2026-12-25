"""The webapi client, as managed by the Jupiter webhooks service."""

# Wiring (ADR 0027): the generated WebAPI client, as the webhooks service holds it.

import httpx2
from jupiter_webapi_client import Client


class WebApiClient:
    """The webapi client, as managed by the Jupiter webhooks service."""

    client: Client

    def __init__(self, webapi_url: str) -> None:
        """Initialize the ports."""
        self.client = Client(
            base_url=webapi_url,
            raise_on_unexpected_status=False,
            # Deliveries are rare, and the WebAPI closes a connection after it
            # answers with an error, so a connection kept for the next delivery
            # would often be one that is no longer there, and fail it for nothing.
            httpx_args={"limits": httpx2.Limits(max_keepalive_connections=0)},
        )
