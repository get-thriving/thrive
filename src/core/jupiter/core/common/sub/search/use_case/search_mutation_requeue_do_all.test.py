"""Tests for putting back in the queue the mutations left half indexed."""

from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus
from jupiter.core.common.sub.search.testing.builders import (
    a_queued_mutation,
    clear_queue,
    search_domain_ref_id,
)
from jupiter.core.common.sub.search.use_case.search_mutation_requeue_do_all import (
    SearchMutationRequeueDoAllArgs,
    SearchMutationRequeueDoAllUseCase,
)
from jupiter.core.testing.world import World


async def test_the_mutations_being_processed_go_back_to_wait(world: World) -> None:
    """A worker that claimed them stopped; another can claim them now."""
    await clear_queue(world)
    record = a_queued_mutation(await search_domain_ref_id(world))
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        await repo.append_unindexed(record)
        await repo.find_all_unindexed_ordered_by_created_time(1, record.created_time)
    world.time.advance(minutes=5)

    await world.execute(
        SearchMutationRequeueDoAllUseCase, SearchMutationRequeueDoAllArgs()
    )

    async with engine.get_unit_of_work() as uow:
        requeued = await uow.search_mutation_log_record_repository.load_by_key_optional(
            record.mutation_id
        )
    assert requeued is not None
    assert (requeued.status, requeued.last_modified_time) == (
        SearchMutationLogStatus.UNINDEXED,
        world.time.get_current_time(),
    )
