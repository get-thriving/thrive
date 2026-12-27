from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.occasion_update_args import OccasionUpdateArgs
from ...models.occasion_update_result import OccasionUpdateResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: OccasionUpdateArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/occasion-update-and-sync",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | OccasionUpdateResult | None:
    if response.status_code == 200:
        response_200 = OccasionUpdateResult.from_dict(response.json())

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
) -> Response[ErrorResponse | OccasionUpdateResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: OccasionUpdateArgs | Unset = UNSET,
) -> Response[ErrorResponse | OccasionUpdateResult]:
    """The command for updating an occasion and syncing its tasks, in one call.

    The same change to the occasion as its update makes, then its tasks and
    blocks are made again from it, so it is no longer waiting to be synced.
    This is the update the API and MCP use: a caller there wants it done, not
    fast (ADR 0029).

    Args:
        body (OccasionUpdateArgs | Unset): OccasionUpdate args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | OccasionUpdateResult]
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
    body: OccasionUpdateArgs | Unset = UNSET,
) -> ErrorResponse | OccasionUpdateResult | None:
    """The command for updating an occasion and syncing its tasks, in one call.

    The same change to the occasion as its update makes, then its tasks and
    blocks are made again from it, so it is no longer waiting to be synced.
    This is the update the API and MCP use: a caller there wants it done, not
    fast (ADR 0029).

    Args:
        body (OccasionUpdateArgs | Unset): OccasionUpdate args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | OccasionUpdateResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: OccasionUpdateArgs | Unset = UNSET,
) -> Response[ErrorResponse | OccasionUpdateResult]:
    """The command for updating an occasion and syncing its tasks, in one call.

    The same change to the occasion as its update makes, then its tasks and
    blocks are made again from it, so it is no longer waiting to be synced.
    This is the update the API and MCP use: a caller there wants it done, not
    fast (ADR 0029).

    Args:
        body (OccasionUpdateArgs | Unset): OccasionUpdate args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | OccasionUpdateResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: OccasionUpdateArgs | Unset = UNSET,
) -> ErrorResponse | OccasionUpdateResult | None:
    """The command for updating an occasion and syncing its tasks, in one call.

    The same change to the occasion as its update makes, then its tasks and
    blocks are made again from it, so it is no longer waiting to be synced.
    This is the update the API and MCP use: a caller there wants it done, not
    fast (ADR 0029).

    Args:
        body (OccasionUpdateArgs | Unset): OccasionUpdate args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | OccasionUpdateResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
