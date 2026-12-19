"""Tests for the Postgres search storage engine."""

from jupiter.core.common.sub.search.impl.postgres.repository import (
    PostgresSearchRepository,
)
from jupiter.core.common.sub.search.impl.postgres.storage_engine import (
    PostgresSearchStorageEngine,
    PostgresSearchUnitOfWork,
)
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_the_search_engine_is(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.the_search_engine_is(
        postgres_world,
        PostgresSearchStorageEngine,
        PostgresSearchRepository,
    )


async def test_the_search_engine_works_after_reading_the_schema(
    postgres_world: World,
) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_search_engine_works_after_reading_the_schema(
        postgres_world
    )


async def test_closing_the_search_engine_leaves_the_database_open(
    postgres_world: World,
) -> None:
    """The connection is the program's, which closes it."""
    await repository_checks.closing_the_search_engine_leaves_the_database_open(
        postgres_world
    )


async def test_a_unit_of_work_is_its_own_context(postgres_world: World) -> None:
    """Entered, it is itself, and leaving it does nothing."""
    async with postgres_world.ports.search_storage_engine.get_unit_of_work() as uow:
        assert isinstance(uow, PostgresSearchUnitOfWork)
        with uow as entered:
            assert entered is uow
