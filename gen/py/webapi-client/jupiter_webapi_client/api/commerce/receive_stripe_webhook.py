from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.receive_stripe_webhook_args import ReceiveStripeWebhookArgs
from ...models.receive_stripe_webhook_result import ReceiveStripeWebhookResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ReceiveStripeWebhookArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/receive-stripe-webhook",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | ReceiveStripeWebhookResult | None:
    if response.status_code == 200:
        response_200 = ReceiveStripeWebhookResult.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = ErrorResponse.from_dict(response.json())

        return response_402

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 406:
        response_406 = ErrorResponse.from_dict(response.json())

        return response_406

    if response.status_code == 409:
        response_409 = ErrorResponse.from_dict(response.json())

        return response_409

    if response.status_code == 410:
        response_410 = ErrorResponse.from_dict(response.json())

        return response_410

    if response.status_code == 422:
        response_422 = ErrorResponse.from_dict(response.json())

        return response_422

    if response.status_code == 426:
        response_426 = ErrorResponse.from_dict(response.json())

        return response_426

    if response.status_code == 429:
        response_429 = ErrorResponse.from_dict(response.json())

        return response_429

    if response.status_code == 502:
        response_502 = ErrorResponse.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | ReceiveStripeWebhookResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveStripeWebhookArgs | Unset = UNSET,
) -> Response[ErrorResponse | ReceiveStripeWebhookResult]:
    """Receive a delivery of Stripe's webhook, and act on the event in it, once.

    The webhooks service takes the delivery from Stripe and hands it over as it
    came, body and signature. There is no user: the signature is the
    authentication, and it is checked here, before anything is read from the body,
    so that this is safe to leave open to anyone who can reach the WebAPI. A
    delivery that isn't Stripe's is refused as invalid input.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe, mirror it, and reconcile it, which issues
    the licenses its payments are due, and emails a self-hosted buyer theirs. A refund is the exception:
    it revokes the
    license that was issued for the invoice it paid. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after all that was done, so that when anything fails the
    delivery fails too, and Stripe sends it again.

    Args:
        body (ReceiveStripeWebhookArgs | Unset): Args for receiving a delivery of Stripe's
            webhook.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ReceiveStripeWebhookResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveStripeWebhookArgs | Unset = UNSET,
) -> ErrorResponse | ReceiveStripeWebhookResult | None:
    """Receive a delivery of Stripe's webhook, and act on the event in it, once.

    The webhooks service takes the delivery from Stripe and hands it over as it
    came, body and signature. There is no user: the signature is the
    authentication, and it is checked here, before anything is read from the body,
    so that this is safe to leave open to anyone who can reach the WebAPI. A
    delivery that isn't Stripe's is refused as invalid input.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe, mirror it, and reconcile it, which issues
    the licenses its payments are due, and emails a self-hosted buyer theirs. A refund is the exception:
    it revokes the
    license that was issued for the invoice it paid. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after all that was done, so that when anything fails the
    delivery fails too, and Stripe sends it again.

    Args:
        body (ReceiveStripeWebhookArgs | Unset): Args for receiving a delivery of Stripe's
            webhook.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ReceiveStripeWebhookResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveStripeWebhookArgs | Unset = UNSET,
) -> Response[ErrorResponse | ReceiveStripeWebhookResult]:
    """Receive a delivery of Stripe's webhook, and act on the event in it, once.

    The webhooks service takes the delivery from Stripe and hands it over as it
    came, body and signature. There is no user: the signature is the
    authentication, and it is checked here, before anything is read from the body,
    so that this is safe to leave open to anyone who can reach the WebAPI. A
    delivery that isn't Stripe's is refused as invalid input.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe, mirror it, and reconcile it, which issues
    the licenses its payments are due, and emails a self-hosted buyer theirs. A refund is the exception:
    it revokes the
    license that was issued for the invoice it paid. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after all that was done, so that when anything fails the
    delivery fails too, and Stripe sends it again.

    Args:
        body (ReceiveStripeWebhookArgs | Unset): Args for receiving a delivery of Stripe's
            webhook.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ReceiveStripeWebhookResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveStripeWebhookArgs | Unset = UNSET,
) -> ErrorResponse | ReceiveStripeWebhookResult | None:
    """Receive a delivery of Stripe's webhook, and act on the event in it, once.

    The webhooks service takes the delivery from Stripe and hands it over as it
    came, body and signature. There is no user: the signature is the
    authentication, and it is checked here, before anything is read from the body,
    so that this is safe to leave open to anyone who can reach the WebAPI. A
    delivery that isn't Stripe's is refused as invalid input.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe, mirror it, and reconcile it, which issues
    the licenses its payments are due, and emails a self-hosted buyer theirs. A refund is the exception:
    it revokes the
    license that was issued for the invoice it paid. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after all that was done, so that when anything fails the
    delivery fails too, and Stripe sends it again.

    Args:
        body (ReceiveStripeWebhookArgs | Unset): Args for receiving a delivery of Stripe's
            webhook.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ReceiveStripeWebhookResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
