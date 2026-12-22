"""Tests for a test indexing for search what it made."""

from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.search.testing.builders import (
    names_in,
    queued_mutation_ids,
    search_for,
)
from jupiter.core.env import Env
from jupiter.core.test_helper.use_case.search_index_backfill_test_helper import (
    SearchIndexBackfillTestHelperArgs,
    SearchIndexBackfillTestHelperUseCase,
)
from jupiter.core.testing.world import World


async def test_what_was_made_is_indexed_and_found(world: World) -> None:
    """The queue of mutations is drained, all of it."""
    await a_todo(world, "Buy milk")
    await a_todo(world, "Buy bread")
    assert await queued_mutation_ids(world) != []

    await world.execute(
        SearchIndexBackfillTestHelperUseCase, SearchIndexBackfillTestHelperArgs()
    )

    assert await queued_mutation_ids(world) == []
    assert sorted(names_in(await search_for(world, "Buy"))) == [
        "Buy bread",
        "Buy milk",
    ]


async def test_an_empty_queue_is_nothing_to_do(world: World) -> None:
    """It ends at once."""
    await world.execute(
        SearchIndexBackfillTestHelperUseCase, SearchIndexBackfillTestHelperArgs()
    )
    await world.execute(
        SearchIndexBackfillTestHelperUseCase, SearchIndexBackfillTestHelperArgs()
    )

    assert await queued_mutation_ids(world) == []


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert SearchIndexBackfillTestHelperUseCase.get_excluded_globally() == [
        Env.PRODUCTION
    ]
