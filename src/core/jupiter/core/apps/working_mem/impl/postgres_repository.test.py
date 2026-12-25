"""Tests for the Postgres based working memory repository."""

from jupiter.core.apps.working_mem.impl.postgres_repository import (
    PostgresWorkingMemRepository,
)
from jupiter.core.apps.working_mem.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresWorkingMemRepository)


async def test_the_working_mem_signing_up_made_is_loaded(postgres_world: World) -> None:
    """Each workspace has one from the start."""
    await repository_checks.the_working_mem_signing_up_made_is_loaded(postgres_world)


async def test_a_second_working_mem_is_refused(postgres_world: World) -> None:
    """A collection has just the one, and it stays."""
    await repository_checks.a_second_working_mem_is_refused(postgres_world)


async def test_an_archived_working_mem_is_loaded_only_when_asked_for(
    postgres_world: World,
) -> None:
    """Otherwise there is none to load."""
    await repository_checks.an_archived_working_mem_is_loaded_only_when_asked_for(
        postgres_world
    )


async def test_an_unknown_collection_has_no_working_mem(postgres_world: World) -> None:
    """Loading it fails."""
    await repository_checks.an_unknown_collection_has_no_working_mem(postgres_world)
