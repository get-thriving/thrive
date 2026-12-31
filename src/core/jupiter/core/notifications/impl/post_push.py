"""Post a push to a push service."""

import httpx

_TIMEOUT = httpx.Timeout(10.0)


async def post_push(
    transport: httpx.AsyncBaseTransport,
    url: str,
    *,
    headers: dict[str, str],
    content: bytes,
) -> httpx.Response:
    """Post a push, and leave no trace of where to.

    It goes straight on the transport: a client logs every address it calls, and Sentry
    takes note of it too, and here the address is a secret. Neither is it to be logged
    from what this raises, a `httpx.HTTPError`, which often has it.
    """
    async with transport:
        response = await transport.handle_async_request(
            httpx.Request(
                "POST",
                url,
                headers=headers,
                content=content,
                extensions={"timeout": _TIMEOUT.as_dict()},
            )
        )
        await response.aread()
        return response
