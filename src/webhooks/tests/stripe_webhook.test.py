"""Tests for the webhooks service, with the WebAPI faked."""

from collections.abc import Iterator
from http import HTTPStatus
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.webhooks import stripe_webhook
from jupiter.webhooks.config import (
    JupiterWebhooksPorts,
    JupiterWebhooksProperties,
    JupiterWebhooksService,
)
from jupiter.webhooks.stripe_webhook import StripeWebhook
from jupiter_webapi_client.models import ReceiveStripeWebhookArgs


class _WebApi:
    """Stands in for the WebAPI call, and notes what it was sent."""

    def __init__(self) -> None:
        self.status = HTTPStatus.OK
        self.sent: list[ReceiveStripeWebhookArgs] = []

    async def __call__(self, *, client: Any, body: ReceiveStripeWebhookArgs) -> Any:
        self.sent.append(body)
        return SimpleNamespace(status_code=self.status)


@pytest.fixture()
def web_api(monkeypatch: pytest.MonkeyPatch) -> _WebApi:
    fake = _WebApi()
    monkeypatch.setattr(stripe_webhook, "receive_stripe_webhook", fake)
    return fake


@pytest.fixture()
def client(web_api: _WebApi) -> Iterator[TestClient]:
    ports = JupiterWebhooksPorts(webapi_client=cast(Any, SimpleNamespace(client=None)))
    global_properties = cast(Any, SimpleNamespace(version="1.0.0"))
    service_properties = JupiterWebhooksProperties(
        host="127.0.0.1",
        port=0,
        sentry_dsn="",
        sentry_traces_sample_rate=0.0,
        webapi_url="http://webapi",
    )
    service = JupiterWebhooksService.build(
        ports, global_properties, service_properties, StripeWebhook
    )
    with TestClient(service._fast_app, raise_server_exceptions=False) as test_client:
        yield test_client


def test_the_service_is_healthy(client: TestClient) -> None:
    assert client.get("/healthz").status_code == 200


def test_a_delivery_is_handed_to_the_webapi_untouched(
    client: TestClient, web_api: _WebApi
) -> None:
    body = '{"id": "evt_1", "name": "Zoë"}'

    response = client.post(
        StripeClient.WEBHOOK_ROUTE,
        content=body.encode("utf-8"),
        headers={"Stripe-Signature": "t=1,v1=abc"},
    )

    assert response.status_code == 200
    assert len(web_api.sent) == 1
    assert web_api.sent[0].payload == body
    assert web_api.sent[0].signature == "t=1,v1=abc"


def test_a_delivery_with_no_signature_is_handed_over_without_one(
    client: TestClient, web_api: _WebApi
) -> None:
    client.post(StripeClient.WEBHOOK_ROUTE, content=b"{}")

    assert web_api.sent[0].signature is None


def test_a_delivery_the_webapi_refuses_is_refused(
    client: TestClient, web_api: _WebApi
) -> None:
    web_api.status = HTTPStatus.UNPROCESSABLE_ENTITY

    assert client.post(StripeClient.WEBHOOK_ROUTE, content=b"{}").status_code == 400


@pytest.mark.parametrize(
    "status",
    [
        HTTPStatus.INTERNAL_SERVER_ERROR,
        HTTPStatus.BAD_GATEWAY,
        HTTPStatus.NOT_ACCEPTABLE,
        HTTPStatus.UNAUTHORIZED,
    ],
)
def test_any_other_answer_of_the_webapi_is_a_failure_so_stripe_tries_again(
    client: TestClient, web_api: _WebApi, status: HTTPStatus
) -> None:
    web_api.status = status

    assert client.post(StripeClient.WEBHOOK_ROUTE, content=b"{}").status_code == 500


def test_a_body_that_is_not_text_is_refused_without_asking_the_webapi(
    client: TestClient, web_api: _WebApi
) -> None:
    response = client.post(StripeClient.WEBHOOK_ROUTE, content=b"\xff\xfe\x00")

    assert response.status_code == 400
    assert web_api.sent == []


def test_a_body_that_is_too_large_is_refused_unread(
    client: TestClient, web_api: _WebApi
) -> None:
    response = client.post(StripeClient.WEBHOOK_ROUTE, content=b"x" * 1_048_577)

    assert response.status_code == 413
    assert web_api.sent == []


def test_only_post_is_accepted(client: TestClient) -> None:
    assert client.get(StripeClient.WEBHOOK_ROUTE).status_code == 405
