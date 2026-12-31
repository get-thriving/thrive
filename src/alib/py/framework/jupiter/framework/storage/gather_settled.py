"""Run reads of one unit of work side by side, and fail only once all have settled."""

import asyncio
from collections.abc import Awaitable
from typing import TypeVar

_T = TypeVar("_T")


async def gather_settled(*aws: Awaitable[_T]) -> tuple[_T, ...]:
    """Await all of the awaitables together, and give their results in order.

    Like `asyncio.gather`, except that when one of them fails, the error is
    raised only after every other one is done. The reads of a unit of work share
    its connection, and `asyncio.gather` would leave the others still running on
    it while the error ends the transaction. Postgres then refuses to roll back,
    since another operation is in progress, and that refusal hides the error.
    """
    results = await asyncio.gather(*aws, return_exceptions=True)
    settled: list[_T] = []
    for result in results:
        if isinstance(result, BaseException):
            raise result
        settled.append(result)
    return tuple(settled)
