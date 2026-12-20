"""Tests for removing a stretch of a habit's streak that does not count."""

import pytest
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.archive import (
    HabitStreakInactivePeriodArchiveArgs,
    HabitStreakInactivePeriodArchiveUseCase,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.remove import (
    HabitStreakInactivePeriodRemoveArgs,
    HabitStreakInactivePeriodRemoveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    an_inactive_period,
    habit_link,
    inactive_periods_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


async def _remove(
    world: World, ref_id: EntityId, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        HabitStreakInactivePeriodRemoveUseCase,
        HabitStreakInactivePeriodRemoveArgs(ref_id=ref_id),
        as_user=as_user,
    )


async def test_the_period_is_removed(world: World) -> None:
    """For good, the others of the habit kept."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    kept = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-05"), ADate.from_str("2026-06-06")
    )

    await _remove(world, period.ref_id)

    assert [p.ref_id for p in await inactive_periods_of(world, habit)] == [kept.ref_id]


async def test_an_archived_period_is_removed_too(world: World) -> None:
    """Archiving it first is no way out."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await world.execute(
        HabitStreakInactivePeriodArchiveUseCase,
        HabitStreakInactivePeriodArchiveArgs(ref_id=period.ref_id),
    )

    await _remove(world, period.ref_id)

    assert await inactive_periods_of(world, habit) == []


async def test_a_writer_removes_one_of_a_shared_habit(world: World) -> None:
    """Writing is changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    await _remove(world, period.ref_id, as_user=bob)

    assert await inactive_periods_of(world, habit) == []


async def test_a_reader_cannot_remove_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, period.ref_id, as_user=bob)
    assert len(await inactive_periods_of(world, habit)) == 1
