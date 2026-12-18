"""The fixtures every unit test of Thrive can use. See ADR 0027.

It is loaded by the unit tests' pytest config (`-p`), so no test imports it:

* `world`: a `World` with one user, who has one workspace.
* `bare_world`: a `World` over a migrated database with no one in it.
* `make_world`: opens a `World` with other settings, as in
  `async with make_world(global_properties=make_global_properties(hosting=...))`.

It imports Thrive only once a fixture runs: pytest loads it before coverage
starts, and a module imported then would count as never run.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from jupiter.core.testing.world import World, WorldSeed


@pytest.fixture(scope="session")
def world_seed(tmp_path_factory: pytest.TempPathFactory) -> WorldSeed:
    """The databases every world starts from, built once per test session."""
    from jupiter.core.testing.world import WorldSeed

    return asyncio.run(WorldSeed.build(tmp_path_factory.mktemp("world-seed")))


@pytest.fixture()
def make_world(
    world_seed: WorldSeed, tmp_path: Path
) -> Callable[..., AbstractAsyncContextManager[World]]:
    """Open a world on a fresh copy of the seed, with what `World.open` takes."""

    @asynccontextmanager
    async def _make_world(*, bare: bool = False, **kwargs: Any) -> AsyncIterator[World]:
        from jupiter.core.testing.world import World

        directory = tmp_path / f"world-{len(list(tmp_path.glob('world-*')))}"
        directory.mkdir()
        db_path = world_seed.copy_to(directory, bare=bare)
        async with World.open(
            db_path,
            image_root=directory / "images",
            seed=None if bare else world_seed,
            **kwargs,
        ) as world:
            yield world

    return _make_world


@pytest.fixture()
async def world(
    make_world: Callable[..., AbstractAsyncContextManager[World]],
) -> AsyncIterator[World]:
    """A world with one user, who has one workspace."""
    async with make_world() as the_world:
        yield the_world


@pytest.fixture()
async def bare_world(
    make_world: Callable[..., AbstractAsyncContextManager[World]],
) -> AsyncIterator[World]:
    """A world over a migrated database with no one in it."""
    async with make_world(bare=True) as the_world:
        yield the_world
