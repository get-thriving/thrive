"""Tests for indexing for search the mutations in the queue."""

import pytest
from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus
from jupiter.core.common.sub.search.service.mutation_indexing import (
    SearchIndexingForMutationService,
)
from jupiter.core.common.sub.search.testing.builders import (
    a_chore_named,
    clear_queue,
    names_in,
    queued_mutation_ids,
    search_domain_ref_id,
    search_for,
)
from jupiter.core.common.sub.search.use_case.search_mutation_log_drain_do_all import (
    SearchMutationLogDrainDoAllArgs,
    SearchMutationLogDrainDoAllUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.mutation_id import MutationId


async def _statuses(world: World) -> list[SearchMutationLogStatus]:
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        records = await uow.search_mutation_log_record_repository.find_all(
            domain_ref_id
        )
    return [
        record.status
        for record in sorted(records, key=lambda record: record.created_time)
    ]


async def test_what_queued_mutations_did_is_indexed(world: World) -> None:
    """And they are marked indexed."""
    await clear_queue(world)
    await a_chore_named(world, "Books")

    await world.execute(
        SearchMutationLogDrainDoAllUseCase, SearchMutationLogDrainDoAllArgs()
    )

    assert names_in(await search_for(world, "Books")) == ["Books"]
    assert await _statuses(world) == [SearchMutationLogStatus.INDEXED]


async def test_a_mutation_that_cannot_be_indexed_is_marked_in_error(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The others in the batch are indexed all the same."""
    await clear_queue(world)
    await a_chore_named(world, "Books")
    (failing,) = await queued_mutation_ids(world)
    world.time.advance(minutes=5)
    await a_chore_named(world, "Movies")
    apply_for_mutation = SearchIndexingForMutationService.apply_for_mutation

    async def fail_for_one(
        service: SearchIndexingForMutationService, mutation_id: MutationId
    ) -> None:
        if mutation_id == failing:
            raise RuntimeError("The index is down")
        await apply_for_mutation(service, mutation_id)

    monkeypatch.setattr(
        SearchIndexingForMutationService, "apply_for_mutation", fail_for_one
    )

    claimed = await world.use_case(SearchMutationLogDrainDoAllUseCase).drain_one_batch()

    assert claimed == 2
    assert await _statuses(world) == [
        SearchMutationLogStatus.ERROR,
        SearchMutationLogStatus.INDEXED,
    ]
    assert names_in(await search_for(world, "Movies")) == ["Movies"]


async def test_an_empty_queue_is_nothing_to_do(world: World) -> None:
    """No mutation is claimed."""
    await clear_queue(world)

    claimed = await world.use_case(SearchMutationLogDrainDoAllUseCase).drain_one_batch()

    assert claimed == 0
