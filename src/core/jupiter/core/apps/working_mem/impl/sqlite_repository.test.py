"""Tests for the Sqlite based working memory repository."""

from jupiter.core.apps.working_mem.impl.sqlite_repository import (
    SqliteWorkingMemRepository,
)
from jupiter.core.apps.working_mem.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteWorkingMemRepository)


async def test_the_working_mem_signing_up_made_is_loaded(sqlite_world: World) -> None:
    """Each workspace has one from the start."""
    await repository_checks.the_working_mem_signing_up_made_is_loaded(sqlite_world)


async def test_a_second_working_mem_is_refused(sqlite_world: World) -> None:
    """A collection has just the one, and it stays."""
    await repository_checks.a_second_working_mem_is_refused(sqlite_world)


async def test_an_archived_working_mem_is_loaded_only_when_asked_for(
    sqlite_world: World,
) -> None:
    """Otherwise there is none to load."""
    await repository_checks.an_archived_working_mem_is_loaded_only_when_asked_for(
        sqlite_world
    )


async def test_an_unknown_collection_has_no_working_mem(sqlite_world: World) -> None:
    """Loading it fails."""
    await repository_checks.an_unknown_collection_has_no_working_mem(sqlite_world)
