"""Tests for the Sqlite search storage engine."""

from jupiter.core.common.sub.search.impl.sqlite.repository import SqliteSearchRepository
from jupiter.core.common.sub.search.impl.sqlite.storage_engine import (
    SqliteSearchStorageEngine,
    SqliteSearchUnitOfWork,
)
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_the_search_engine_is(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.the_search_engine_is(
        sqlite_world,
        SqliteSearchStorageEngine,
        SqliteSearchRepository,
    )


async def test_the_search_engine_works_after_reading_the_schema(
    sqlite_world: World,
) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_search_engine_works_after_reading_the_schema(
        sqlite_world
    )


async def test_closing_the_search_engine_leaves_the_database_open(
    sqlite_world: World,
) -> None:
    """The connection is the program's, which closes it."""
    await repository_checks.closing_the_search_engine_leaves_the_database_open(
        sqlite_world
    )


async def test_a_unit_of_work_is_its_own_context(sqlite_world: World) -> None:
    """Entered, it is itself, and leaving it does nothing."""
    async with sqlite_world.ports.search_storage_engine.get_unit_of_work() as uow:
        assert isinstance(uow, SqliteSearchUnitOfWork)
        with uow as entered:
            assert entered is uow
