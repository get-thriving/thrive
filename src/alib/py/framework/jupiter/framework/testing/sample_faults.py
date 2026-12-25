"""Faults to put in the sample's repositories, for the paths only a race takes."""

from collections.abc import Awaitable, Callable

import pytest


def found_twice(
    monkeypatch: pytest.MonkeyPatch, repository: object, finder: str
) -> None:
    """Make a repository's finder give each of what it finds twice.

    The second time something is acted on it is gone, as if a removal running
    at the same time had got to it first.
    """
    repository_type = type(repository)
    original: Callable[..., Awaitable[list[object]]] = getattr(repository_type, finder)

    async def twice(self: object, *args: object, **kwargs: object) -> list[object]:
        found = await original(self, *args, **kwargs)
        return [*found, *found]

    monkeypatch.setattr(repository_type, finder, twice)
