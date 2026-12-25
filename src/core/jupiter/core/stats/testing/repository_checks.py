"""What the stats log entry repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.stats.log import StatsLog
from jupiter.core.stats.log_entry import StatsLogEntry, StatsLogEntryRepository
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def repository_is(world: World, entries: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(StatsLogEntryRepository), entries)
        assert isinstance(uow.get_for(StatsLogEntry), entries)


async def the_last_entries_come_newest_first(world: World) -> None:
    """As many as asked for, of the one log only."""
    made = []
    async with world.uow() as uow:
        log = await uow.get_for(StatsLog).load_by_parent(world.workspace_ref_id)
    for _ in range(3):
        async with world.uow() as uow:
            made.append(
                await uow.get_for(StatsLogEntry).create(
                    StatsLogEntry.new_log_entry(
                        world.domain_context(),
                        log.ref_id,
                        [SyncTarget.HABITS],
                        world.time.get_current_date(),
                    )
                )
            )
        world.time.advance(minutes=1)

    async with world.uow() as uow:
        repo = uow.get(StatsLogEntryRepository)
        two = await repo.find_last(log.ref_id, 2)
        none = await repo.find_last(log.ref_id, 0)
        all_of_them = await repo.find_last(log.ref_id, 1000)

    assert [e.ref_id for e in two] == [made[2].ref_id, made[1].ref_id]
    assert none == []
    assert [e.ref_id for e in all_of_them] == [e.ref_id for e in reversed(made)]


async def entries_made_at_once_come_newest_first(world: World) -> None:
    """By when they were made."""
    async with world.uow() as uow:
        log = await uow.get_for(StatsLog).load_by_parent(world.workspace_ref_id)
        made = [
            await uow.get_for(StatsLogEntry).create(
                StatsLogEntry.new_log_entry(
                    world.domain_context(),
                    log.ref_id,
                    [SyncTarget.HABITS],
                    world.time.get_current_date(),
                )
            )
            for _ in range(3)
        ]
        found = await uow.get(StatsLogEntryRepository).find_last(log.ref_id, 3)

    assert [e.ref_id for e in found] == [e.ref_id for e in reversed(made)]


async def the_limit_is_bounded(world: World) -> None:
    """From none to a thousand."""
    async with world.uow() as uow:
        log = await uow.get_for(StatsLog).load_by_parent(world.workspace_ref_id)
        repo = uow.get(StatsLogEntryRepository)
        with pytest.raises(InputValidationError):
            await repo.find_last(log.ref_id, -1)
        with pytest.raises(InputValidationError):
            await repo.find_last(log.ref_id, 1001)
