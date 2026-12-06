from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.load_self_hosted_checkout_result_args import LoadSelfHostedCheckoutResultArgs
from ...models.load_self_hosted_checkout_result_result import LoadSelfHostedCheckoutResultResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LoadSelfHostedCheckoutResultArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/load-self-hosted-checkout-result",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | LoadSelfHostedCheckoutResultResult | None:
    if response.status_code == 200:
        response_200 = LoadSelfHostedCheckoutResultResult.from_dict(response.json())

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
) -> Response[ErrorResponse | LoadSelfHostedCheckoutResultResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LoadSelfHostedCheckoutResultArgs | Unset = UNSET,
) -> Response[ErrorResponse | LoadSelfHostedCheckoutResultResult]:
    """Say how a self-hosted purchase went, and hand over the license when it is in.

    It is for the page Stripe sends the buyer back to, which has the id of the
    Checkout session in its address. Whoever has that id is who paid, so it is
    what the license is given against, as no one has an account. Stripe is asked
    about the session, and only one that this deployment made, for the
    self-hosted price, is answered: anything else is not found.

    The license is issued when Stripe's webhook has been handled, a moment after
    the buyer is sent back, so until then the answer is `waiting`, and the page
    asks again. This never issues anything itself.

    Args:
        body (LoadSelfHostedCheckoutResultArgs | Unset): Load self-hosted checkout result args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | LoadSelfHostedCheckoutResultResult]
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
    body: LoadSelfHostedCheckoutResultArgs | Unset = UNSET,
) -> ErrorResponse | LoadSelfHostedCheckoutResultResult | None:
    """Say how a self-hosted purchase went, and hand over the license when it is in.

    It is for the page Stripe sends the buyer back to, which has the id of the
    Checkout session in its address. Whoever has that id is who paid, so it is
    what the license is given against, as no one has an account. Stripe is asked
    about the session, and only one that this deployment made, for the
    self-hosted price, is answered: anything else is not found.

    The license is issued when Stripe's webhook has been handled, a moment after
    the buyer is sent back, so until then the answer is `waiting`, and the page
    asks again. This never issues anything itself.

    Args:
        body (LoadSelfHostedCheckoutResultArgs | Unset): Load self-hosted checkout result args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | LoadSelfHostedCheckoutResultResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LoadSelfHostedCheckoutResultArgs | Unset = UNSET,
) -> Response[ErrorResponse | LoadSelfHostedCheckoutResultResult]:
    """Say how a self-hosted purchase went, and hand over the license when it is in.

    It is for the page Stripe sends the buyer back to, which has the id of the
    Checkout session in its address. Whoever has that id is who paid, so it is
    what the license is given against, as no one has an account. Stripe is asked
    about the session, and only one that this deployment made, for the
    self-hosted price, is answered: anything else is not found.

    The license is issued when Stripe's webhook has been handled, a moment after
    the buyer is sent back, so until then the answer is `waiting`, and the page
    asks again. This never issues anything itself.

    Args:
        body (LoadSelfHostedCheckoutResultArgs | Unset): Load self-hosted checkout result args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | LoadSelfHostedCheckoutResultResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LoadSelfHostedCheckoutResultArgs | Unset = UNSET,
) -> ErrorResponse | LoadSelfHostedCheckoutResultResult | None:
    """Say how a self-hosted purchase went, and hand over the license when it is in.

    It is for the page Stripe sends the buyer back to, which has the id of the
    Checkout session in its address. Whoever has that id is who paid, so it is
    what the license is given against, as no one has an account. Stripe is asked
    about the session, and only one that this deployment made, for the
    self-hosted price, is answered: anything else is not found.

    The license is issued when Stripe's webhook has been handled, a moment after
    the buyer is sent back, so until then the answer is `waiting`, and the page
    asks again. This never issues anything itself.

    Args:
        body (LoadSelfHostedCheckoutResultArgs | Unset): Load self-hosted checkout result args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | LoadSelfHostedCheckoutResultResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
