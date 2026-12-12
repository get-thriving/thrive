"""A webhook service at the framework level."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, Final, Generic, TypeVar

import uvicorn
from fastapi import FastAPI, Request, Response, status
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.ports import Ports
from jupiter.framework.service.service import Service
from jupiter.framework.service.webhook.webhook import Webhook
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery
from jupiter.framework.service.webhook.webhook_result import WebhookResult
from jupiter.framework.service_properties import ServiceProperties

LOGGER = logging.getLogger(__name__)

_PortsT = TypeVar("_PortsT", bound=Ports)
_GlobalPropertiesT = TypeVar("_GlobalPropertiesT", bound=GlobalProperties)
_ServicePropertiesT = TypeVar("_ServicePropertiesT", bound=ServiceProperties)
_WebhookServiceT = TypeVar("_WebhookServiceT", bound="WebhookService[Any, Any, Any]")  # type: ignore[explicit-any]

# Webhook bodies are a few kilobytes. A body past this is refused unread.
_MAX_BODY_BYTES: Final[int] = 1_048_576
_TOO_LARGE: Final[int] = 413


class WebhookService(
    Service[_PortsT, _GlobalPropertiesT, _ServicePropertiesT],
    ABC,
    Generic[_PortsT, _GlobalPropertiesT, _ServicePropertiesT],
):
    """A service that other systems push events to.

    Each webhook is a POST route, handed the body exactly as it was sent and the
    headers, and it answers 200 for what it took, 400 for what it refused, and
    500 for any failure, so that the sender tries again. The service itself does
    nothing with a delivery: that is for the webhooks, so that this is the one
    place for what they all need (a size limit now, and later whatever else).
    """

    _fast_app: Final[FastAPI]
    _webhooks: list[Webhook[_PortsT, _GlobalPropertiesT, _ServicePropertiesT]]

    def __init__(
        self,
        ports: _PortsT,
        global_properties: _GlobalPropertiesT,
        service_properties: _ServicePropertiesT,
        webhooks: list[Webhook[_PortsT, _GlobalPropertiesT, _ServicePropertiesT]],
    ) -> None:
        """Initialize the service."""
        super().__init__(ports, global_properties, service_properties)
        self._fast_app = FastAPI(
            title=self.description,
            version=self.version,
            openapi_url=None,
            docs_url=None,
            redoc_url=None,
        )
        self._webhooks = webhooks

    @classmethod
    def build(  # type: ignore[explicit-any]
        cls: type[_WebhookServiceT],
        ports: _PortsT,
        global_properties: _GlobalPropertiesT,
        service_properties: _ServicePropertiesT,
        *webhook_builders: Callable[
            [_PortsT, _GlobalPropertiesT, _ServicePropertiesT],
            Webhook[_PortsT, _GlobalPropertiesT, _ServicePropertiesT],
        ],
    ) -> _WebhookServiceT:
        """Build the service."""
        webhooks = [
            builder(ports, global_properties, service_properties)
            for builder in webhook_builders
        ]
        service = cls(ports, global_properties, service_properties, list(webhooks))

        @service._fast_app.get(service.healthz_route, status_code=status.HTTP_200_OK)
        async def healthz() -> None:
            """Health check endpoint."""
            return None

        for webhook in service._webhooks:
            service._attach(webhook)

        return service

    async def run(self) -> None:
        """Run the service."""
        config = uvicorn.Config(
            self._fast_app,
            host=self.host,
            port=self.port,
            log_config=None,
            log_level="info",
        )
        server = uvicorn.Server(config)
        await server.serve()

    def _attach(
        self, webhook: Webhook[_PortsT, _GlobalPropertiesT, _ServicePropertiesT]
    ) -> None:
        async def endpoint(request: Request) -> Response:
            declared = request.headers.get("content-length")
            if declared is not None and declared.isdigit():
                if int(declared) > _MAX_BODY_BYTES:
                    return Response(status_code=_TOO_LARGE)
            payload = await request.body()
            if len(payload) > _MAX_BODY_BYTES:
                return Response(status_code=_TOO_LARGE)
            delivery = WebhookDelivery(
                payload=payload,
                headers={
                    name.lower(): value for name, value in request.headers.items()
                },
            )
            try:
                result = await webhook.receive(delivery)
            except Exception:
                LOGGER.exception("Webhook %s failed", webhook.path)
                return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
            if result == WebhookResult.REFUSED:
                return Response(status_code=status.HTTP_400_BAD_REQUEST)
            return Response(status_code=status.HTTP_200_OK)

        self._fast_app.add_api_route(
            webhook.path,
            endpoint,
            methods=["POST"],
            name=f"webhook_{webhook.path.strip('/').replace('/', '_').replace('-', '_')}",
        )

    @property
    @abstractmethod
    def description(self) -> str:
        """The description of the service."""

    @property
    @abstractmethod
    def version(self) -> str:
        """The version of the service."""

    @property
    @abstractmethod
    def host(self) -> str:
        """The host of the service."""

    @property
    @abstractmethod
    def port(self) -> int:
        """The port of the service."""

    @property
    def healthz_route(self) -> str:
        """The healthz route of the service."""
        return "/healthz"
