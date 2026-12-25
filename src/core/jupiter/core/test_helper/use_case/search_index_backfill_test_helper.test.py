"""Tests for a test indexing for search what it made."""

import pytest
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.search.testing.builders import (
    names_in,
    queued_mutation_ids,
    search_for,
)
from jupiter.core.common.sub.search.use_case.search_mutation_log_drain_do_all import (
    SearchMutationLogDrainDoAllUseCase,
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


async def test_a_queue_that_never_empties_is_given_up_on(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """After so many batches, so the tests do not hang."""
    batches: list[None] = []

    async def always_one(_self: SearchMutationLogDrainDoAllUseCase) -> int:
        batches.append(None)
        return 1

    monkeypatch.setattr(
        SearchMutationLogDrainDoAllUseCase, "drain_one_batch", always_one
    )

    await world.execute(
        SearchIndexBackfillTestHelperUseCase, SearchIndexBackfillTestHelperArgs()
    )

    assert len(batches) == 500


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert SearchIndexBackfillTestHelperUseCase.get_excluded_globally() == [
        Env.PRODUCTION
    ]
