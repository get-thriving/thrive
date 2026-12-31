"""Tests for putting a stack of habits in the calendar."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_habit_stack import (
    TimeEventInDayBlockCreateForHabitStackArgs,
    TimeEventInDayBlockCreateForHabitStackUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import a_habit, a_habit_stack
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def _args(stack_ref_id: EntityId) -> TimeEventInDayBlockCreateForHabitStackArgs:
    return TimeEventInDayBlockCreateForHabitStackArgs(
        habit_stack_ref_id=stack_ref_id,
        start_date=ADate.from_str("2026-06-16"),
        start_time_in_day=TimeInDay.from_parts(7, 0),
        duration_mins=30,
        buffer_before_mins=None,
        buffer_after_mins=None,
    )


async def test_each_habit_in_the_stack_gets_a_block(world: World) -> None:
    """All at the same time."""
    members = [(await a_habit(world)).ref_id, (await a_habit(world)).ref_id]
    stack_ref_id = await a_habit_stack(world, members)

    result = await world.execute(
        TimeEventInDayBlockCreateForHabitStackUseCase, _args(stack_ref_id)
    )

    assert {block.owner.ref_id for block in result.new_time_events} == set(members)
    assert {block.owner.the_type for block in result.new_time_events} == {
        NamedEntityTag.HABIT.value
    }
    assert {block.start_time_in_day for block in result.new_time_events} == {
        TimeInDay.from_parts(7, 0)
    }


async def test_an_empty_stack_gets_no_blocks(world: World) -> None:
    """There is nothing to put in the calendar."""
    stack_ref_id = await a_habit_stack(world, [])

    result = await world.execute(
        TimeEventInDayBlockCreateForHabitStackUseCase, _args(stack_ref_id)
    )

    assert result.new_time_events == []


async def test_another_user_cannot_put_my_stack_in_their_calendar(world: World) -> None:
    """Not without it being shared with them."""
    stack_ref_id = await a_habit_stack(world, [(await a_habit(world)).ref_id])
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockCreateForHabitStackUseCase,
            _args(stack_ref_id),
            as_user=bob,
        )
