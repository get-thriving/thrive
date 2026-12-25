"""Tests for marking a stretch of a habit's streak as not counting."""

import pytest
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
from jupiter.framework.errors import InputValidationError


async def test_a_period_is_made_for_the_habit(world: World) -> None:
    """With its name and its days."""
    habit = await a_habit(world)

    period = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-15")
    )

    (stored,) = await inactive_periods_of(world, habit)
    assert stored.ref_id == period.ref_id
    assert str(stored.name) == "Sick"
    assert stored.start_date == ADate.from_str("2026-06-01")
    assert stored.end_date == ADate.from_str("2026-06-15")


async def test_a_period_that_runs_backwards_is_refused(world: World) -> None:
    """It starts before it ends."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError):
        await an_inactive_period(
            world, habit, ADate.from_str("2026-06-10"), ADate.from_str("2026-06-01")
        )


async def test_a_period_that_ends_after_today_is_refused(world: World) -> None:
    """The future has not been missed yet."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError):
        await an_inactive_period(
            world, habit, ADate.from_str("2026-06-10"), ADate.from_str("2026-06-16")
        )


async def test_a_writer_makes_one_for_a_shared_habit(world: World) -> None:
    """Writing is changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    await an_inactive_period(
        world,
        habit,
        ADate.from_str("2026-06-01"),
        ADate.from_str("2026-06-02"),
        as_user=bob,
    )

    assert len(await inactive_periods_of(world, habit)) == 1


async def test_a_reader_cannot_make_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_inactive_period(
            world,
            habit,
            ADate.from_str("2026-06-01"),
            ADate.from_str("2026-06-02"),
            as_user=bob,
        )
    assert await inactive_periods_of(world, habit) == []
