"""What the journal and journal stats repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.journals.root import (
    Journal,
    JournalExistsForDatePeriodCombinationError,
    JournalRepository,
)
from jupiter.core.apps.journals.stats import JournalStats, JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    the_journal_collection,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)


async def repositories_are(world: World, journals: type, stats: type) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(Journal), journals)
        assert isinstance(uow.get(JournalStatsRepository), stats)


async def _in_range(
    world: World,
    periods: list[RecurringTaskPeriod],
    start: str,
    end: str,
    allow_archived: bool | JupiterArchivalReason | list[JupiterArchivalReason] = False,
) -> list[str]:
    collection = await the_journal_collection(world)
    async with world.uow() as uow:
        journals = await uow.get(JournalRepository).find_all_in_range(
            parent_ref_id=collection.ref_id,
            allow_archived=allow_archived,
            filter_periods=periods,
            filter_start_date=ADate.from_str(start),
            filter_end_date=ADate.from_str(end),
        )
    return sorted(str(journal.name) for journal in journals)


async def journals_are_found_by_period_and_day(world: World) -> None:
    """Those of the periods asked for, written from the first day to the last."""
    await a_journal(world, "2026-06-14", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-06-21", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-06-22", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.MONTHLY)

    days = await _in_range(
        world, [RecurringTaskPeriod.DAILY], "2026-06-15", "2026-06-21"
    )
    week = await _in_range(
        world,
        [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
        "2026-06-15",
        "2026-06-15",
    )
    none = await _in_range(world, [], "2026-01-01", "2026-12-31")

    assert days == [
        "Daily journal for 2026-06-15",
        "Daily journal for 2026-06-21",
    ]
    assert week == [
        "Daily journal for 2026-06-15",
        "Weekly journal for 2026-06-15",
    ]
    assert none == []


async def archived_journals_are_found_as_asked(world: World) -> None:
    """All of them, those archived for some reasons, or none."""
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.DAILY)
    by_user = await a_journal(world, "2026-06-16", RecurringTaskPeriod.DAILY)
    by_gc = await a_journal(world, "2026-06-17", RecurringTaskPeriod.DAILY)
    async with world.uow() as uow:
        for journal, reason in (
            (by_user, JupiterArchivalReason.USER),
            (by_gc, JupiterArchivalReason.GC),
        ):
            await uow.get_for(Journal).save(
                journal.mark_archived(world.domain_context(), reason)
            )

    async def found(
        allow_archived: bool | JupiterArchivalReason | list[JupiterArchivalReason],
    ) -> list[str]:
        days = await _in_range(
            world,
            [RecurringTaskPeriod.DAILY],
            "2026-06-15",
            "2026-06-17",
            allow_archived,
        )
        return [day[-2:] for day in days]

    assert await found(False) == ["15"]
    assert await found(True) == ["15", "16", "17"]
    assert await found(JupiterArchivalReason.GC) == ["15", "17"]
    assert await found([JupiterArchivalReason.USER]) == ["15", "16"]


async def a_journal_is_written_once_per_period(world: World) -> None:
    """Two weekly journals in one week clash, a daily one besides does not."""
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.DAILY)

    with pytest.raises(JournalExistsForDatePeriodCombinationError):
        await a_journal(world, "2026-06-17", RecurringTaskPeriod.WEEKLY)


def _stats(journal_ref_id: EntityId, day: str = "2026-06-15") -> JournalStats:
    return JournalStats.new_stats(
        make_domain_context(),
        journal_ref_id=journal_ref_id,
        today=ADate.from_str(day),
        period=RecurringTaskPeriod.WEEKLY,
        sources=[],
    )


async def stats_are_made_once_per_journal(world: World) -> None:
    """With the journal, so a second set is refused."""
    journal = await a_journal(world)

    async with world.uow() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.get(JournalStatsRepository).create(_stats(journal.ref_id))


async def stats_are_saved_found_and_removed(world: World) -> None:
    """For one journal or several."""
    first = await a_journal(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    second = await a_journal(world, "2026-06-15", RecurringTaskPeriod.DAILY)

    async with world.uow() as uow:
        repository = uow.get(JournalStatsRepository)
        saved = await repository.save(_stats(first.ref_id, "2026-06-20"))
        loaded = await repository.load_by_key_optional(first.ref_id)
        one = await repository.find_all(first.ref_id)
        both = await repository.find_all([first.ref_id, second.ref_id])
        await repository.remove(second.ref_id)
        gone = await repository.load_by_key_optional(second.ref_id)

    assert loaded == saved
    assert loaded.report.today == ADate.from_str("2026-06-20")
    assert [stats.journal.ref_id for stats in one] == [first.ref_id]
    assert {stats.journal.ref_id for stats in both} == {first.ref_id, second.ref_id}
    assert gone is None


async def stats_of_an_unknown_journal_are_not_found(world: World) -> None:
    """Nothing is kept for it, and nothing can be changed."""
    async with world.uow() as uow:
        repository = uow.get(JournalStatsRepository)
        assert await repository.load_by_key_optional(EntityId("404")) is None
        assert await repository.find_all(EntityId("404")) == []
        with pytest.raises(RecordNotFoundError):
            await repository.save(_stats(EntityId("404")))
        with pytest.raises(RecordNotFoundError):
            await repository.remove(EntityId("404"))
