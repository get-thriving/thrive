from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_checkout_session_args import CreateCheckoutSessionArgs
from ...models.create_checkout_session_result import CreateCheckoutSessionResult
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateCheckoutSessionArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/create-checkout-session",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CreateCheckoutSessionResult | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = CreateCheckoutSessionResult.from_dict(response.json())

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
) -> Response[CreateCheckoutSessionResult | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateCheckoutSessionArgs | Unset = UNSET,
) -> Response[CreateCheckoutSessionResult | ErrorResponse]:
    """Start a Checkout for a hosted subscription, for the user who asks.

    It is open to a user whose account is read-only, since paying is how they
    get out of it. The user becomes a customer the first time, which is what ties
    what they pay to them. A user who already has a subscription that is not
    over is sent to the customer portal instead, where they can change plan or
    cancel, so nobody pays twice for the same thing.

    To hold to that, Stripe is asked, not the mirror, which only learns of a
    payment when its webhook arrives. The Checkouts the user left open are ended
    first, so that none of them can be paid after Stripe was asked, and the new
    one is made so that requests arriving together don't make two.

    Args:
        body (CreateCheckoutSessionArgs | Unset): Create checkout session args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateCheckoutSessionResult | ErrorResponse]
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
    client: AuthenticatedClient,
    body: CreateCheckoutSessionArgs | Unset = UNSET,
) -> CreateCheckoutSessionResult | ErrorResponse | None:
    """Start a Checkout for a hosted subscription, for the user who asks.

    It is open to a user whose account is read-only, since paying is how they
    get out of it. The user becomes a customer the first time, which is what ties
    what they pay to them. A user who already has a subscription that is not
    over is sent to the customer portal instead, where they can change plan or
    cancel, so nobody pays twice for the same thing.

    To hold to that, Stripe is asked, not the mirror, which only learns of a
    payment when its webhook arrives. The Checkouts the user left open are ended
    first, so that none of them can be paid after Stripe was asked, and the new
    one is made so that requests arriving together don't make two.

    Args:
        body (CreateCheckoutSessionArgs | Unset): Create checkout session args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateCheckoutSessionResult | ErrorResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateCheckoutSessionArgs | Unset = UNSET,
) -> Response[CreateCheckoutSessionResult | ErrorResponse]:
    """Start a Checkout for a hosted subscription, for the user who asks.

    It is open to a user whose account is read-only, since paying is how they
    get out of it. The user becomes a customer the first time, which is what ties
    what they pay to them. A user who already has a subscription that is not
    over is sent to the customer portal instead, where they can change plan or
    cancel, so nobody pays twice for the same thing.

    To hold to that, Stripe is asked, not the mirror, which only learns of a
    payment when its webhook arrives. The Checkouts the user left open are ended
    first, so that none of them can be paid after Stripe was asked, and the new
    one is made so that requests arriving together don't make two.

    Args:
        body (CreateCheckoutSessionArgs | Unset): Create checkout session args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateCheckoutSessionResult | ErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CreateCheckoutSessionArgs | Unset = UNSET,
) -> CreateCheckoutSessionResult | ErrorResponse | None:
    """Start a Checkout for a hosted subscription, for the user who asks.

    It is open to a user whose account is read-only, since paying is how they
    get out of it. The user becomes a customer the first time, which is what ties
    what they pay to them. A user who already has a subscription that is not
    over is sent to the customer portal instead, where they can change plan or
    cancel, so nobody pays twice for the same thing.

    To hold to that, Stripe is asked, not the mirror, which only learns of a
    payment when its webhook arrives. The Checkouts the user left open are ended
    first, so that none of them can be paid after Stripe was asked, and the new
    one is made so that requests arriving together don't make two.

    Args:
        body (CreateCheckoutSessionArgs | Unset): Create checkout session args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateCheckoutSessionResult | ErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
