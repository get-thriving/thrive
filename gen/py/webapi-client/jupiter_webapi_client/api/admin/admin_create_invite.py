from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_create_invite_args import AdminCreateInviteArgs
from ...models.admin_create_invite_result import AdminCreateInviteResult
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AdminCreateInviteArgs | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin-create-invite",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AdminCreateInviteResult | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = AdminCreateInviteResult.from_dict(response.json())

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
) -> Response[AdminCreateInviteResult | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: AdminCreateInviteArgs | Unset = UNSET,
) -> Response[AdminCreateInviteResult | ErrorResponse]:
    """Invite someone to sign up on this instance, for an admin.

    The invite is for one email address, which the sign-up has to use, and is
    good for a while. Whoever has the link and the address can sign up. It sits
    under the admin domain of the admin who makes it. It holds a seat of the
    license until it is used, revoked or expires, so it is refused when there
    are none left.

    Args:
        body (AdminCreateInviteArgs | Unset): Admin create invite args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCreateInviteResult | ErrorResponse]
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
    body: AdminCreateInviteArgs | Unset = UNSET,
) -> AdminCreateInviteResult | ErrorResponse | None:
    """Invite someone to sign up on this instance, for an admin.

    The invite is for one email address, which the sign-up has to use, and is
    good for a while. Whoever has the link and the address can sign up. It sits
    under the admin domain of the admin who makes it. It holds a seat of the
    license until it is used, revoked or expires, so it is refused when there
    are none left.

    Args:
        body (AdminCreateInviteArgs | Unset): Admin create invite args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCreateInviteResult | ErrorResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: AdminCreateInviteArgs | Unset = UNSET,
) -> Response[AdminCreateInviteResult | ErrorResponse]:
    """Invite someone to sign up on this instance, for an admin.

    The invite is for one email address, which the sign-up has to use, and is
    good for a while. Whoever has the link and the address can sign up. It sits
    under the admin domain of the admin who makes it. It holds a seat of the
    license until it is used, revoked or expires, so it is refused when there
    are none left.

    Args:
        body (AdminCreateInviteArgs | Unset): Admin create invite args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCreateInviteResult | ErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: AdminCreateInviteArgs | Unset = UNSET,
) -> AdminCreateInviteResult | ErrorResponse | None:
    """Invite someone to sign up on this instance, for an admin.

    The invite is for one email address, which the sign-up has to use, and is
    good for a while. Whoever has the link and the address can sign up. It sits
    under the admin domain of the admin who makes it. It holds a seat of the
    license until it is used, revoked or expires, so it is refused when there
    are none left.

    Args:
        body (AdminCreateInviteArgs | Unset): Admin create invite args.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCreateInviteResult | ErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
