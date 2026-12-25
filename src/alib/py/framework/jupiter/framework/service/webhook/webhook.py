"""A webhook of a webhook service."""

import re
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.ports import Ports
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery
from jupiter.framework.service.webhook.webhook_result import WebhookResult
from jupiter.framework.service_properties import ServiceProperties

_PortsT = TypeVar("_PortsT", bound=Ports)
_GlobalPropertiesT = TypeVar("_GlobalPropertiesT", bound=GlobalProperties)
_ServicePropertiesT = TypeVar("_ServicePropertiesT", bound=ServiceProperties)

_PATH_RE = re.compile(r"^(/[a-z][a-z0-9-]*)+$")


class Webhook(ABC, Generic[_PortsT, _GlobalPropertiesT, _ServicePropertiesT]):
    """A webhook of a webhook service: one URL that someone else calls.

    What a webhook does with a delivery is up to it, and the service around it
    gives it a place to be, and the rest that all of them need.
    """

    _ports: _PortsT
    _global_properties: _GlobalPropertiesT
    _service_properties: _ServicePropertiesT

    def __init__(
        self,
        ports: _PortsT,
        global_properties: _GlobalPropertiesT,
        service_properties: _ServicePropertiesT,
    ) -> None:
        """Initialize the webhook."""
        if not _PATH_RE.match(self.path):
            raise ValueError(f"Invalid webhook path: {self.path}")
        self._ports = ports
        self._global_properties = global_properties
        self._service_properties = service_properties

    @property
    @abstractmethod
    def path(self) -> str:
        """The path of the webhook, like `/payments/provider-webhook`."""

    @abstractmethod
    async def receive(self, delivery: WebhookDelivery) -> WebhookResult:
        """Act on a delivery, or refuse it.

        Anything that is raised is a failure, and the sender is told so.
        """
