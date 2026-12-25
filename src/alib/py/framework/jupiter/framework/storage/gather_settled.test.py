"""Tests for running reads side by side until all have settled."""

import asyncio

import pytest
from jupiter.framework.storage.gather_settled import gather_settled


async def test_the_results_come_in_order() -> None:
    """Whichever finishes first."""

    async def after(delay: float, value: int) -> int:
        await asyncio.sleep(delay)
        return value

    assert await gather_settled(after(0.02, 1), after(0, 2), after(0.01, 3)) == (
        1,
        2,
        3,
    )


async def test_an_error_is_raised_once_the_others_are_done() -> None:
    """The first one in order, not the first to happen."""
    finished: list[str] = []

    async def slow() -> None:
        await asyncio.sleep(0.02)
        finished.append("slow")

    async def fails(message: str, delay: float) -> None:
        await asyncio.sleep(delay)
        raise ValueError(message)

    with pytest.raises(ValueError, match="second"):
        await gather_settled(slow(), fails("second", 0.01), fails("third", 0))

    assert finished == ["slow"]


async def test_nothing_to_wait_for_gives_nothing() -> None:
    """No awaitables, no results."""
    assert await gather_settled() == ()
