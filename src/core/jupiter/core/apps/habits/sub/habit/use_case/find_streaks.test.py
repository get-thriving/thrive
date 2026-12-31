"""Tests for finding the streaks of several habits at once."""

from typing import Any

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.find_streaks import (
    HabitFindStreaksArgs,
    HabitFindStreaksResult,
    HabitFindStreaksUseCase,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.archive import (
    HabitStreakInactivePeriodArchiveArgs,
    HabitStreakInactivePeriodArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    an_inactive_period,
    habit_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> HabitFindStreaksResult:
    fields: dict[str, Any] = {
        "filter_ref_ids": None,
        "filter_only_key": None,
        "include_streak_marks_earliest_date": None,
        "include_streak_marks_latest_date": None,
    }
    fields.update(options)
    return await world.execute(
        HabitFindStreaksUseCase, HabitFindStreaksArgs(**fields), as_user=as_user
    )


def _names(result: HabitFindStreaksResult) -> list[str]:
    return sorted(str(entry.habit.name) for entry in result.entries)


async def test_nothing_is_found_when_there_is_nothing(world: World) -> None:
    """Over the year up to today, by default."""
    result = await _find(world)

    assert result.entries == []
    assert result.streak_mark_earliest_date == ADate.from_str("2025-06-15")
    assert result.streak_mark_latest_date == ADate.from_str("2026-06-15")


async def test_a_habit_comes_with_its_marks_up_to_the_last_day(world: World) -> None:
    """Those of the days asked for, the rest of the week left out."""
    await a_habit(world)

    (entry,) = (await _find(world)).entries

    assert [str(mark.date) for mark in entry.streak_marks] == ["2026-06-15"]


async def test_the_days_can_be_chosen(world: World) -> None:
    """Both ends counted."""
    await a_habit(world)

    result = await _find(
        world,
        include_streak_marks_earliest_date=ADate.from_str("2026-06-16"),
        include_streak_marks_latest_date=ADate.from_str("2026-06-18"),
    )

    (entry,) = result.entries
    assert sorted(str(mark.date) for mark in entry.streak_marks) == [
        "2026-06-16",
        "2026-06-17",
        "2026-06-18",
    ]
    assert result.streak_mark_earliest_date == ADate.from_str("2026-06-16")


async def test_days_that_run_backwards_are_refused(world: World) -> None:
    """The first day comes before the last."""
    with pytest.raises(InputValidationError):
        await _find(
            world,
            include_streak_marks_earliest_date=ADate.from_str("2026-06-18"),
            include_streak_marks_latest_date=ADate.from_str("2026-06-16"),
        )


async def test_inactive_periods_come_with_their_habit_in_order(world: World) -> None:
    """Archived ones too, so that they can be shown as such."""
    reading = await a_habit(world, "Read a book")
    running = await a_habit(world, "Go for a run")
    late = await an_inactive_period(
        world, reading, ADate.from_str("2026-05-10"), ADate.from_str("2026-05-12")
    )
    early = await an_inactive_period(
        world, reading, ADate.from_str("2026-05-01"), ADate.from_str("2026-05-03")
    )
    await world.execute(
        HabitStreakInactivePeriodArchiveUseCase,
        HabitStreakInactivePeriodArchiveArgs(ref_id=late.ref_id),
    )
    await an_inactive_period(
        world, running, ADate.from_str("2025-01-01"), ADate.from_str("2025-01-02")
    )

    entries = {str(entry.habit.name): entry for entry in (await _find(world)).entries}

    assert [p.ref_id for p in entries["Read a book"].streak_inactive_periods] == [
        early.ref_id,
        late.ref_id,
    ]
    assert entries["Go for a run"].streak_inactive_periods == []


async def test_habits_are_found_by_id_or_by_being_key(world: World) -> None:
    """And archived ones never."""
    reading = await a_habit(world, "Read a book")
    await a_habit(world, "Go for a run", is_key=True)
    gone = await a_habit(world, "Gone", is_key=True)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=gone.ref_id))

    assert _names(await _find(world)) == ["Go for a run", "Read a book"]
    assert _names(await _find(world, filter_ref_ids=[reading.ref_id])) == [
        "Read a book"
    ]
    assert _names(await _find(world, filter_only_key=True)) == ["Go for a run"]
    only_key_of_none = await _find(
        world, filter_ref_ids=[reading.ref_id], filter_only_key=True
    )
    assert only_key_of_none.entries == []


async def test_shared_habits_are_found_by_those_they_are_shared_with(
    world: World,
) -> None:
    """With their streaks, the owner's other habits not."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await a_habit(world, "Private")
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    (entry,) = (await _find(world, as_user=bob)).entries

    assert entry.habit.ref_id == habit.ref_id
    assert len(entry.streak_marks) == 1


async def test_without_habits_there_are_no_streaks(world: World) -> None:
    """The feature is off."""
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world)


async def test_the_last_day_is_the_one_it_is_for_the_user(world: World) -> None:
    """And the first one a year before, whatever the day in UTC."""
    await spend_the_evening_in_new_york(world)

    result = await _find(world)

    assert result.streak_mark_latest_date == ADate.from_str("2026-06-30")
    assert result.streak_mark_earliest_date == ADate.from_str("2025-06-30")
