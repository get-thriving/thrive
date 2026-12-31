"""Tests for moving a journal in time."""

import pytest
from jupiter.core.apps.journals.root import (
    CannotModifyGeneratedJournalError,
    JournalExistsForDatePeriodCombinationError,
)
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    generated_journals,
    journal_link,
    load_journal,
)
from jupiter.core.apps.journals.use_case.change_time_config import (
    JournalChangeTimeConfigArgs,
    JournalChangeTimeConfigUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def _move(
    ref_id: EntityId,
    day: str | None = None,
    period: RecurringTaskPeriod | None = None,
) -> JournalChangeTimeConfigArgs:
    return JournalChangeTimeConfigArgs(
        ref_id=ref_id,
        right_now=(
            UpdateAction.change_to(ADate.from_str(day))
            if day is not None
            else UpdateAction.do_nothing()
        ),
        period=(
            UpdateAction.change_to(period)
            if period is not None
            else UpdateAction.do_nothing()
        ),
    )


async def test_a_written_journal_moves_to_another_day_and_period(
    world: World,
) -> None:
    """It is named for them."""
    journal = await a_journal(world)

    await world.execute(
        JournalChangeTimeConfigUseCase,
        _move(journal.ref_id, "2026-07-01", RecurringTaskPeriod.MONTHLY),
    )

    moved = await load_journal(world, journal)
    assert moved.right_now == ADate.from_str("2026-07-01")
    assert moved.period == RecurringTaskPeriod.MONTHLY
    assert moved.name == EntityName("Monthly journal for 2026-07-01")


async def test_it_cannot_move_onto_a_journal_already_there(world: World) -> None:
    """One journal per period and day."""
    await a_journal(world, "2026-06-22")
    journal = await a_journal(world)

    with pytest.raises(JournalExistsForDatePeriodCombinationError):
        await world.execute(
            JournalChangeTimeConfigUseCase, _move(journal.ref_id, "2026-06-22")
        )


async def test_a_generated_journal_stays_where_it_was_made(world: World) -> None:
    """Its generation decides when it is."""
    [journal] = await generated_journals(world)

    with pytest.raises(CannotModifyGeneratedJournalError):
        await world.execute(
            JournalChangeTimeConfigUseCase, _move(journal.ref_id, "2026-07-01")
        )


async def test_a_writer_can_move_a_shared_journal(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.WRITER)
    await invite(world, journal_link(journal), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalChangeTimeConfigUseCase,
            _move(journal.ref_id, "2026-07-01"),
            as_user=carol,
        )
    await world.execute(
        JournalChangeTimeConfigUseCase,
        _move(journal.ref_id, "2026-07-01"),
        as_user=bob,
    )

    assert (await load_journal(world, journal)).right_now == ADate.from_str(
        "2026-07-01"
    )
