"""Tests for resetting a habit's streak, by marking all of it so far as not counting."""

import pytest
from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.reset import (
    HabitStreakInactivePeriodResetArgs,
    HabitStreakInactivePeriodResetResult,
    HabitStreakInactivePeriodResetUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    habit_link,
    inactive_periods_of,
    streak_marks_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError


async def _reset(
    world: World, habit: Habit, *, as_user: EntityId | None = None
) -> HabitStreakInactivePeriodResetResult:
    return await world.execute(
        HabitStreakInactivePeriodResetUseCase,
        HabitStreakInactivePeriodResetArgs(
            habit_ref_id=habit.ref_id, name=EntityName("Fresh start")
        ),
        as_user=as_user,
    )


async def test_the_streak_is_reset_from_its_first_mark_to_yesterday(
    world: World,
) -> None:
    """Today stays open."""
    habit = await a_habit(world)
    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).create(
            HabitStreakMark.new_mark(
                world.domain_context(),
                habit_ref_id=habit.ref_id,
                date=ADate.from_str("2026-06-01"),
                statuses={},
            )
        )
    world.time.advance(days=3)

    result = await _reset(world, habit)

    assert str(result.new_period.name) == "Fresh start"
    assert result.new_period.start_date == ADate.from_str("2026-06-01")
    assert result.new_period.end_date == ADate.from_str("2026-06-17")
    assert len(await inactive_periods_of(world, habit)) == 1


async def test_with_no_marks_it_starts_when_the_habit_was_made(world: World) -> None:
    """There is nothing earlier."""
    habit = await a_habit(world)
    async with world.uow() as uow:
        for mark in await streak_marks_of(world, habit):
            await uow.get(HabitStreakMarkRepository).remove(
                (mark.habit.ref_id, mark.date)
            )
    world.time.advance(days=2)

    result = await _reset(world, habit)

    assert result.new_period.start_date == ADate.from_str("2026-06-15")
    assert result.new_period.end_date == ADate.from_str("2026-06-16")


async def test_a_habit_made_today_has_nothing_to_reset(world: World) -> None:
    """Its streak starts today, which stays open."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError):
        await _reset(world, habit)
    assert await inactive_periods_of(world, habit) == []


async def test_a_writer_resets_a_shared_habit(world: World) -> None:
    """Writing is changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    world.time.advance(days=1)

    await _reset(world, habit, as_user=bob)

    assert len(await inactive_periods_of(world, habit)) == 1


async def test_a_reader_cannot_reset_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)
    world.time.advance(days=1)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _reset(world, habit, as_user=bob)
