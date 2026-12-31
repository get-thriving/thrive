"""Tests for changing a stretch of a habit's streak that does not count."""

import pytest
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.update import (
    HabitStreakInactivePeriodUpdateArgs,
    HabitStreakInactivePeriodUpdateUseCase,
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
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError


async def _update(
    world: World,
    ref_id: EntityId,
    start: str,
    end: str,
    name: str = "Away",
    *,
    as_user: EntityId | None = None,
) -> None:
    await world.execute(
        HabitStreakInactivePeriodUpdateUseCase,
        HabitStreakInactivePeriodUpdateArgs(
            ref_id=ref_id,
            name=EntityName(name),
            start_date=ADate.from_str(start),
            end_date=ADate.from_str(end),
        ),
        as_user=as_user,
    )


async def test_the_name_and_the_days_change(world: World) -> None:
    """All at once."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )

    await _update(world, period.ref_id, "2026-05-20", "2026-06-10")

    (stored,) = await inactive_periods_of(world, habit)
    assert str(stored.name) == "Away"
    assert stored.start_date == ADate.from_str("2026-05-20")
    assert stored.end_date == ADate.from_str("2026-06-10")


async def test_days_that_run_backwards_or_past_today_are_refused(world: World) -> None:
    """As when it is made."""
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )

    with pytest.raises(InputValidationError):
        await _update(world, period.ref_id, "2026-06-05", "2026-06-04")
    with pytest.raises(InputValidationError):
        await _update(world, period.ref_id, "2026-06-05", "2026-06-20")


async def test_a_writer_changes_one_of_a_shared_habit(world: World) -> None:
    """Writing is changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    await _update(world, period.ref_id, "2026-06-01", "2026-06-03", as_user=bob)

    (stored,) = await inactive_periods_of(world, habit)
    assert stored.end_date == ADate.from_str("2026-06-03")


async def test_a_reader_cannot_change_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, period.ref_id, "2026-06-01", "2026-06-03", as_user=bob)


async def test_someone_else_cannot_change_one(world: World) -> None:
    """Not having been invited."""
    bob = await another_user(world)
    habit = await a_habit(world)
    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, period.ref_id, "2026-06-01", "2026-06-03", as_user=bob)
    (stored,) = await inactive_periods_of(world, habit)
    assert str(stored.name) == "Sick"
