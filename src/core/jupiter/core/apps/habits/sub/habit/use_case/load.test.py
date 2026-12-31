"""Tests for loading a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.load import (
    HabitLoadArgs,
    HabitLoadUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


def _args(
    habit_ref_id: EntityId,
    *,
    allow_archived: bool | None = None,
    inbox_task_retrieve_offset: int | None = None,
    include_streak_marks_earliest_date: ADate | None = None,
    include_streak_marks_latest_date: ADate | None = None,
) -> HabitLoadArgs:
    return HabitLoadArgs(
        ref_id=habit_ref_id,
        allow_archived=allow_archived,
        inbox_task_retrieve_offset=inbox_task_retrieve_offset,
        include_streak_marks_earliest_date=include_streak_marks_earliest_date,
        include_streak_marks_latest_date=include_streak_marks_latest_date,
    )


async def test_the_owner_loads_a_habit_with_what_hangs_off_it(world: World) -> None:
    """And their own access to it."""
    habit = await a_dressed_up_habit(world)

    result = await world.execute(HabitLoadUseCase, _args(habit.ref_id))

    assert result.habit.ref_id == habit.ref_id
    assert len(result.inbox_tasks) == 1
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_habit_is_loaded_only_when_asked(world: World) -> None:
    """With its archived task."""
    habit = await a_habit(world)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(HabitLoadUseCase, _args(habit.ref_id, allow_archived=False))
    result = await world.execute(
        HabitLoadUseCase, _args(habit.ref_id, allow_archived=True)
    )

    assert result.habit.archived
    assert [it.archived for it in result.inbox_tasks] == [True]


async def test_a_negative_offset_is_refused(world: World) -> None:
    """There is no page before the first."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError, match="inbox_task_retrieve_offset"):
        await world.execute(
            HabitLoadUseCase, _args(habit.ref_id, inbox_task_retrieve_offset=-1)
        )


async def test_streak_days_that_run_backwards_are_refused(world: World) -> None:
    """The first day comes before the last."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError, match="streak_mark"):
        await world.execute(
            HabitLoadUseCase,
            _args(
                habit.ref_id,
                include_streak_marks_earliest_date=ADate.from_str("2026-06-10"),
                include_streak_marks_latest_date=ADate.from_str("2026-06-01"),
            ),
        )


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    result = await world.execute(HabitLoadUseCase, _args(habit.ref_id), as_user=bob)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(HabitLoadUseCase, _args(habit.ref_id), as_user=carol)
