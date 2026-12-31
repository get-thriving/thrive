"""What the task generation log entry repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.gen.log import GenLog
from jupiter.core.gen.log_entry import GenLogEntry, GenLogEntryRepository
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


def _new_entry(world: World, log: GenLog) -> GenLogEntry:
    return GenLogEntry.new_log_entry(
        world.domain_context(),
        gen_log_ref_id=log.ref_id,
        gen_even_if_not_modified=False,
        today=world.time.get_current_date(),
        gen_targets=[SyncTarget.HABITS],
        period=None,
        filter_aspect_ref_ids=None,
        filter_habit_ref_ids=None,
        filter_chore_ref_ids=None,
        filter_metric_ref_ids=None,
        filter_person_ref_ids=None,
        filter_slack_task_ref_ids=None,
        filter_email_task_ref_ids=None,
    )


async def repository_is(world: World, entries: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(GenLogEntryRepository), entries)
        assert isinstance(uow.get_for(GenLogEntry), entries)


async def the_last_entries_come_newest_first(world: World) -> None:
    """As many as asked for, of the one log only."""
    made = []
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)
    for _ in range(3):
        async with world.uow() as uow:
            made.append(await uow.get_for(GenLogEntry).create(_new_entry(world, log)))
        world.time.advance(minutes=1)

    async with world.uow() as uow:
        repo = uow.get(GenLogEntryRepository)
        two = await repo.find_last(log.ref_id, 2)
        none = await repo.find_last(log.ref_id, 0)
        all_of_them = await repo.find_last(log.ref_id, 1000)

    assert [e.ref_id for e in two] == [made[2].ref_id, made[1].ref_id]
    assert none == []
    assert [e.ref_id for e in all_of_them] == [e.ref_id for e in reversed(made)]


async def entries_made_at_once_come_newest_first(world: World) -> None:
    """By when they were made."""
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)
        made = [
            await uow.get_for(GenLogEntry).create(_new_entry(world, log))
            for _ in range(3)
        ]
        found = await uow.get(GenLogEntryRepository).find_last(log.ref_id, 3)

    assert [e.ref_id for e in found] == [e.ref_id for e in reversed(made)]


async def the_limit_is_bounded(world: World) -> None:
    """From none to a thousand."""
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)
        repo = uow.get(GenLogEntryRepository)
        with pytest.raises(InputValidationError):
            await repo.find_last(log.ref_id, -1)
        with pytest.raises(InputValidationError):
            await repo.find_last(log.ref_id, 1001)
