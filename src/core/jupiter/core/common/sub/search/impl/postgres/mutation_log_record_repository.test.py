"""Tests for the Postgres queue of mutations to index for search."""

from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_a_queued_mutation_is_created_loaded_saved_and_removed(
    postgres_world: World,
) -> None:
    """Once for each mutation."""
    await repository_checks.a_queued_mutation_is_created_loaded_saved_and_removed(
        postgres_world
    )


async def test_a_mutation_is_queued_once(postgres_world: World) -> None:
    """Queueing it again changes nothing."""
    await repository_checks.a_mutation_is_queued_once(postgres_world)


async def test_the_oldest_queued_mutations_are_claimed(postgres_world: World) -> None:
    """As many as asked, each once, while being processed."""
    await repository_checks.the_oldest_queued_mutations_are_claimed(postgres_world)


async def test_a_queued_mutation_changes_status_and_is_put_back(
    postgres_world: World,
) -> None:
    """Those left processing go back to wait, the others stay."""
    await repository_checks.a_queued_mutation_changes_status_and_is_put_back(
        postgres_world
    )
