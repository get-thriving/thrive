"""Tests for the webhook service: its routes and what they answer."""

import logging
from collections.abc import Iterator

import pytest
import uvicorn
from jupiter.framework.service.webhook.service import WebhookService
from jupiter.framework.service.webhook.webhook import Webhook
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery
from jupiter.framework.service.webhook.webhook_result import WebhookResult
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from starlette.testclient import TestClient

_Base = Webhook[SamplePorts, SampleGlobalProperties, SampleServiceProperties]


class _Recording(_Base):
    """Takes what is signed `ok`, refuses the rest, and fails on `boom`."""

    deliveries: list[WebhookDelivery]

    @property
    def path(self) -> str:
        return "/shop/paid-hook"

    async def receive(self, delivery: WebhookDelivery) -> WebhookResult:
        self.deliveries.append(delivery)
        if delivery.payload == b"boom":
            raise RuntimeError("the shop is closed")
        if delivery.headers.get("x-signature") == "ok":
            return WebhookResult.ACCEPTED
        return WebhookResult.REFUSED


class _Service(
    WebhookService[SamplePorts, SampleGlobalProperties, SampleServiceProperties]
):
    """The service, with nothing to say about itself."""

    @property
    def description(self) -> str:
        return "Webhooks"

    @property
    def version(self) -> str:
        return "1"

    @property
    def host(self) -> str:
        return "127.0.0.1"

    @property
    def port(self) -> int:
        return 0


def _recording(
    ports: SamplePorts,
    global_properties: SampleGlobalProperties,
    service_properties: SampleServiceProperties,
) -> _Base:
    webhook = _Recording(ports, global_properties, service_properties)
    webhook.deliveries = []
    return webhook


@pytest.fixture()
def service() -> _Service:
    """The service with the one webhook."""
    return _Service.build(
        SamplePorts(), SampleGlobalProperties(), SampleServiceProperties(), _recording
    )


@pytest.fixture()
def client(service: _Service) -> Iterator[TestClient]:
    """A client of the service."""
    with TestClient(service._fast_app) as client:
        yield client


def _deliveries(service: _Service) -> list[WebhookDelivery]:
    webhook = service._webhooks[0]
    assert isinstance(webhook, _Recording)
    return webhook.deliveries


def test_the_service_is_healthy(client: TestClient) -> None:
    """At its health route."""
    assert client.get("/healthz").status_code == 200


def test_an_accepted_delivery_is_a_success(
    service: _Service, client: TestClient
) -> None:
    """And the webhook gets the body as it was sent, with lowercase headers."""
    response = client.post(
        "/shop/paid-hook", content=b'{"paid": 1}', headers={"X-Signature": "ok"}
    )

    assert response.status_code == 200
    (delivery,) = _deliveries(service)
    assert delivery.payload == b'{"paid": 1}'
    assert delivery.headers["x-signature"] == "ok"
    assert all(name == name.lower() for name in delivery.headers)


def test_a_refused_delivery_is_a_bad_request(client: TestClient) -> None:
    """The sender should not deliver it again."""
    response = client.post("/shop/paid-hook", content=b"{}")

    assert response.status_code == 400


def test_a_failed_delivery_is_a_server_error(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    """So the sender tries again, and the failure is logged."""
    with caplog.at_level(logging.ERROR):
        response = client.post("/shop/paid-hook", content=b"boom")

    assert response.status_code == 500
    assert "Webhook /shop/paid-hook failed" in caplog.text


def test_a_webhook_only_takes_posts(client: TestClient) -> None:
    """Nothing else is routed to it."""
    assert client.get("/shop/paid-hook").status_code == 405


def test_a_body_said_to_be_too_large_is_not_read(
    service: _Service, client: TestClient
) -> None:
    """Its declared length is enough."""
    response = client.post(
        "/shop/paid-hook",
        content=b"{}",
        headers={"Content-Length": str(2 * 1024 * 1024)},
    )

    assert response.status_code == 413
    assert _deliveries(service) == []


def test_a_body_too_large_is_refused_whatever_it_declared(
    service: _Service, client: TestClient
) -> None:
    """A chunked body says no length, and is measured when read."""

    def chunks() -> Iterator[bytes]:
        for _ in range(17):
            yield b"x" * 65536

    response = client.post("/shop/paid-hook", content=chunks())

    assert response.status_code == 413
    assert _deliveries(service) == []


def test_the_route_is_named_for_the_path(service: _Service) -> None:
    """The name has no slashes or dashes."""
    names = {getattr(route, "name", None) for route in service._fast_app.routes}

    assert "webhook_shop_paid_hook" in names


async def test_running_serves_the_app_on_the_host_and_port(
    service: _Service, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the service's own logging, not uvicorn's."""
    served: list[uvicorn.Config] = []

    async def _serve(server: uvicorn.Server) -> None:
        served.append(server.config)

    monkeypatch.setattr(uvicorn.Server, "serve", _serve)

    await service.run()

    (config,) = served
    assert config.app is service._fast_app
    assert (config.host, config.port) == ("127.0.0.1", 0)
    assert config.log_config is None
