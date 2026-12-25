"""Tests for archiving a stretch of a habit's streak that does not count."""

import pytest
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.archive import (
    HabitStreakInactivePeriodArchiveArgs,
    HabitStreakInactivePeriodArchiveUseCase,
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


async def _archive(
    world: World, ref_id: EntityId, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        HabitStreakInactivePeriodArchiveUseCase,
        HabitStreakInactivePeriodArchiveArgs(ref_id=ref_id),
        as_user=as_user,
    )


async def test_the_period_is_archived(world: World) -> None:
    """Kept, and shown as such."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )

    await _archive(world, period.ref_id)

    (stored,) = await inactive_periods_of(world, habit)
    assert stored.archived


async def test_archiving_it_again_is_harmless(world: World) -> None:
    """It stays archived."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await _archive(world, period.ref_id)

    await _archive(world, period.ref_id)

    (stored,) = await inactive_periods_of(world, habit)
    assert stored.archived


async def test_a_writer_archives_one_of_a_shared_habit(world: World) -> None:
    """Writing is changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    await _archive(world, period.ref_id, as_user=bob)

    (stored,) = await inactive_periods_of(world, habit)
    assert stored.archived


async def test_a_reader_cannot_archive_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, period.ref_id, as_user=bob)
    (stored,) = await inactive_periods_of(world, habit)
    assert not stored.archived
