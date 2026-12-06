from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_invoice_page_args import CreateInvoicePageArgs
from ...models.create_invoice_page_result import CreateInvoicePageResult
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateInvoicePageArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/create-invoice-page",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CreateInvoicePageResult | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = CreateInvoicePageResult.from_dict(response.json())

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
) -> Response[CreateInvoicePageResult | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateInvoicePageArgs | Unset = UNSET,
) -> Response[CreateInvoicePageResult | ErrorResponse]:
    """Get the address of Stripe's page for an invoice of the user who asks.

    The page shows the invoice, with its receipt and PDF, to whoever has the
    address, without signing in. Stripe lets the address expire, so it is asked
    for each time and never kept. It is open to a user whose account is
    read-only, as the rest of billing is.

    Args:
        body (CreateInvoicePageArgs | Unset): Create invoice page args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateInvoicePageResult | ErrorResponse]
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
    body: CreateInvoicePageArgs | Unset = UNSET,
) -> CreateInvoicePageResult | ErrorResponse | None:
    """Get the address of Stripe's page for an invoice of the user who asks.

    The page shows the invoice, with its receipt and PDF, to whoever has the
    address, without signing in. Stripe lets the address expire, so it is asked
    for each time and never kept. It is open to a user whose account is
    read-only, as the rest of billing is.

    Args:
        body (CreateInvoicePageArgs | Unset): Create invoice page args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateInvoicePageResult | ErrorResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateInvoicePageArgs | Unset = UNSET,
) -> Response[CreateInvoicePageResult | ErrorResponse]:
    """Get the address of Stripe's page for an invoice of the user who asks.

    The page shows the invoice, with its receipt and PDF, to whoever has the
    address, without signing in. Stripe lets the address expire, so it is asked
    for each time and never kept. It is open to a user whose account is
    read-only, as the rest of billing is.

    Args:
        body (CreateInvoicePageArgs | Unset): Create invoice page args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateInvoicePageResult | ErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CreateInvoicePageArgs | Unset = UNSET,
) -> CreateInvoicePageResult | ErrorResponse | None:
    """Get the address of Stripe's page for an invoice of the user who asks.

    The page shows the invoice, with its receipt and PDF, to whoever has the
    address, without signing in. Stripe lets the address expire, so it is asked
    for each time and never kept. It is open to a user whose account is
    read-only, as the rest of billing is.

    Args:
        body (CreateInvoicePageArgs | Unset): Create invoice page args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateInvoicePageResult | ErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
