"""Tests for working out the stats of a journal again."""

import pytest
from jupiter.core.apps.journals.root import Journal
from jupiter.core.apps.journals.stats import JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import a_journal, journal_link
from jupiter.core.apps.journals.use_case.refresh_stats import (
    JournalRefreshStatsArgs,
    JournalRefreshStatsUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _tasks_created(world: World, journal: Journal) -> int:
    async with world.uow() as uow:
        stats = await uow.get(JournalStatsRepository).load_by_key_optional(
            journal.ref_id
        )
    assert stats is not None
    return stats.report.global_inbox_tasks_summary.created.total_cnt


async def _refresh(
    world: World, journal: Journal, as_user: EntityId | None = None
) -> None:
    await world.execute(
        JournalRefreshStatsUseCase,
        JournalRefreshStatsArgs(ref_id=journal.ref_id),
        as_user=as_user,
    )


async def test_the_stats_report_what_happened_in_the_period(world: World) -> None:
    """They start empty and count the tasks made since."""
    journal = await a_journal(world)
    await a_todo_task(world, "Buy milk")
    await a_todo_task(world, "Call Grace")

    assert await _tasks_created(world, journal) == 0
    await _refresh(world, journal)

    assert await _tasks_created(world, journal) == 2


async def test_a_writer_refreshes_a_shared_journal_from_the_owners_work(
    world: World,
) -> None:
    """Ada's tasks are counted, not Bob's."""
    bob = await another_user(world)
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.WRITER)
    await a_todo_task(world, "Buy milk")
    await a_todo_task(world, "Fix the bike", as_user=bob)
    await a_todo_task(world, "Paint the fence", as_user=bob)

    await _refresh(world, journal, as_user=bob)

    assert await _tasks_created(world, journal) == 1


async def test_a_reader_cannot_refresh_it(world: World) -> None:
    """It changes the journal."""
    bob = await another_user(world)
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _refresh(world, journal, as_user=bob)
