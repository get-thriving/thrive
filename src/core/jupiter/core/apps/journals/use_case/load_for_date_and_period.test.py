"""Tests for loading the journal of a period, by a day in it."""

from jupiter.core.apps.journals.testing.builders import a_journal, journal_link
from jupiter.core.apps.journals.use_case.archive import (
    JournalArchiveArgs,
    JournalArchiveUseCase,
)
from jupiter.core.apps.journals.use_case.load_for_date_and_period import (
    JournalLoadForDateAndPeriodArgs,
    JournalLoadForDateAndPeriodResult,
    JournalLoadForDateAndPeriodUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World,
    day: str = "2026-06-17",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    allow_archived: bool = False,
    as_user: EntityId | None = None,
) -> JournalLoadForDateAndPeriodResult:
    return await world.execute(
        JournalLoadForDateAndPeriodUseCase,
        JournalLoadForDateAndPeriodArgs(
            right_now=ADate.from_str(day),
            period=period,
            allow_archived=allow_archived,
        ),
        as_user=as_user,
    )


async def test_the_journal_of_the_period_is_found_with_the_ones_under_it(
    world: World,
) -> None:
    """By any day in the period, with its stats."""
    weekly = await a_journal(world, "2026-06-15")
    daily = await a_journal(world, "2026-06-18", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-06-22")
    await a_journal(world, "2026-06-01", RecurringTaskPeriod.MONTHLY)

    result = await _load(world)

    assert result.journal is not None
    assert result.journal.ref_id == weekly.ref_id
    assert result.journal_stats is not None
    assert result.journal_stats.journal.ref_id == weekly.ref_id
    assert [it.ref_id for it in result.sub_period_journals] == [daily.ref_id]


async def test_a_period_without_a_journal_has_none(world: World) -> None:
    """But still the ones under it."""
    daily = await a_journal(world, "2026-06-18", RecurringTaskPeriod.DAILY)

    result = await _load(world)

    assert result.journal is None
    assert result.journal_stats is None
    assert [it.ref_id for it in result.sub_period_journals] == [daily.ref_id]


async def test_archived_journals_are_found_when_asked(world: World) -> None:
    """The journal of the period, and the ones under it."""
    weekly = await a_journal(world, "2026-06-15")
    daily = await a_journal(world, "2026-06-18", RecurringTaskPeriod.DAILY)
    for journal in (weekly, daily):
        await world.execute(
            JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id)
        )

    hidden = await _load(world)
    shown = await _load(world, allow_archived=True)

    assert hidden.journal is None
    assert hidden.sub_period_journals == []
    assert shown.journal is not None
    assert shown.journal.ref_id == weekly.ref_id
    assert [it.ref_id for it in shown.sub_period_journals] == [daily.ref_id]


async def test_only_ones_own_journals_are_looked_at(world: World) -> None:
    """A journal shared with Bob lives in Ada's workspace, not his."""
    bob = await another_user(world)
    weekly = await a_journal(world, "2026-06-15")
    await invite(world, journal_link(weekly), bob)

    result = await _load(world, as_user=bob)

    assert result.journal is None
    assert result.sub_period_journals == []
