"""The fixtures every unit test of Thrive can use. See ADR 0027.

It is loaded by the unit tests' pytest config (`-p`), so no test imports it:

* `world`: a `World` with one user, who has one workspace.
* `bare_world`: a `World` over a migrated database with no one in it.
* `make_world`: opens a `World` with other settings, as in
  `async with make_world(global_properties=make_global_properties(hosting=...))`.
* `sqlite_world` and `postgres_world`: a `World` like `world`, always on that
  backend, for the tests of a backend's own code, such as its repositories.

They are on SQLite, or on Postgres with `--storage postgres` (the framework's
plugin has the option, and the server, `postgres_server`).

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
    from jupiter.framework.testing.storage_backend import Backend


def _build_seed(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    backend: Backend,
) -> WorldSeed:
    from jupiter.core.testing.world import WorldSeed

    server = (
        request.getfixturevalue("postgres_server") if backend == "postgres" else None
    )
    return asyncio.run(
        WorldSeed.build(
            tmp_path_factory.mktemp(f"world-seed-{backend}"), backend, server
        )
    )


def _seed_on(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    storage_backend: Backend,
    backend: Backend,
) -> WorldSeed:
    """The seed of `--storage` when it is on that backend, else one of its own."""
    if backend == storage_backend:
        return request.getfixturevalue("world_seed")  # type: ignore[no-any-return]
    return _build_seed(request, tmp_path_factory, backend)


@pytest.fixture(scope="session")
def world_seed(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    storage_backend: Backend,
) -> WorldSeed:
    """The databases every world starts from, built once per test session."""
    return _build_seed(request, tmp_path_factory, storage_backend)


@pytest.fixture(scope="session")
def sqlite_world_seed(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    storage_backend: Backend,
) -> WorldSeed:
    """The seed on SQLite, whatever `--storage` is."""
    return _seed_on(request, tmp_path_factory, storage_backend, "sqlite")


@pytest.fixture(scope="session")
def postgres_world_seed(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    storage_backend: Backend,
) -> WorldSeed:
    """The seed on Postgres, whatever `--storage` is."""
    return _seed_on(request, tmp_path_factory, storage_backend, "postgres")


def _world_maker(
    seed: WorldSeed, tmp_path: Path
) -> Callable[..., AbstractAsyncContextManager[World]]:
    @asynccontextmanager
    async def _make_world(*, bare: bool = False, **kwargs: Any) -> AsyncIterator[World]:
        from jupiter.core.testing.world import World

        directory = tmp_path / f"world-{len(list(tmp_path.glob('world-*')))}"
        directory.mkdir()
        database = await seed.new_database(directory, bare=bare)
        try:
            async with World.open(
                database,
                image_root=directory / "images",
                seed=None if bare else seed,
                **kwargs,
            ) as world:
                yield world
        finally:
            await seed.release(database)

    return _make_world


@pytest.fixture()
def make_world(
    world_seed: WorldSeed, tmp_path: Path
) -> Callable[..., AbstractAsyncContextManager[World]]:
    """Open a world on a fresh copy of the seed, with what `World.open` takes."""
    return _world_maker(world_seed, tmp_path)


@pytest.fixture()
async def sqlite_world(
    sqlite_world_seed: WorldSeed, tmp_path: Path
) -> AsyncIterator[World]:
    """A world with one user and one workspace, always on SQLite.

    For the tests of what only SQLite has, as its repositories.
    """
    async with _world_maker(sqlite_world_seed, tmp_path)() as the_world:
        yield the_world


@pytest.fixture()
async def postgres_world(
    postgres_world_seed: WorldSeed, tmp_path: Path
) -> AsyncIterator[World]:
    """A world with one user and one workspace, always on Postgres.

    For the tests of what only Postgres has, as its repositories.
    """
    async with _world_maker(postgres_world_seed, tmp_path)() as the_world:
        yield the_world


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
