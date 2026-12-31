"""Tests for the Postgres records of where entities are in the search index."""

from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_an_indexing_record_is_created_loaded_saved_and_removed(
    postgres_world: World,
) -> None:
    """Once for each entity."""
    await repository_checks.an_indexing_record_is_created_loaded_saved_and_removed(
        postgres_world
    )


async def test_indexing_records_are_found_by_kind_and_upserted(
    postgres_world: World,
) -> None:
    """An upsert keeps when the record was made."""
    await repository_checks.indexing_records_are_found_by_kind_and_upserted(
        postgres_world
    )


async def test_the_indexing_records_of_a_domain_are_removed(
    postgres_world: World,
) -> None:
    """All of them."""
    await repository_checks.the_indexing_records_of_a_domain_are_removed(postgres_world)
