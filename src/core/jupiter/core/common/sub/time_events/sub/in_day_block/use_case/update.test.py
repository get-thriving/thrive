"""Tests for moving a block of time in a day."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.update import (
    TimeEventInDayBlockUpdateArgs,
    TimeEventInDayBlockUpdateUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_big_plan_block,
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _move(ref_id: EntityId) -> TimeEventInDayBlockUpdateArgs:
    return TimeEventInDayBlockUpdateArgs(
        ref_id=ref_id,
        start_date=UpdateAction.change_to(ADate.from_str("2026-06-17")),
        start_time_in_day=UpdateAction.change_to(TimeInDay.from_parts(11, 15)),
        duration_mins=UpdateAction.do_nothing(),
        buffer_before_mins=UpdateAction.change_to(10),
        buffer_after_mins=UpdateAction.do_nothing(),
    )


async def test_a_block_is_moved(world: World) -> None:
    """What is not changed stays."""
    block = await a_big_plan_block(world)

    result = await world.execute(TimeEventInDayBlockUpdateUseCase, _move(block.ref_id))

    async with world.uow() as uow:
        stored = await uow.get_for(TimeEventInDayBlock).load_by_id(block.ref_id)
    assert stored == result.updated_time_event_in_day_block
    assert stored.start_date == ADate.from_str("2026-06-17")
    assert stored.start_time_in_day == TimeInDay.from_parts(11, 15)
    assert stored.duration_mins == block.duration_mins
    assert stored.buffer_before_mins == 10


async def test_an_events_block_moves_only_with_the_event(world: World) -> None:
    """It is the event's time."""
    event = await an_event_in_day(world, await a_schedule_stream(world))

    with pytest.raises(InputValidationError, match="Cannot update a linked"):
        await world.execute(
            TimeEventInDayBlockUpdateUseCase,
            _move(event.new_time_event_in_day_block.ref_id),
        )


async def test_another_user_cannot_move_my_block(world: World) -> None:
    """Not without what it is for being shared with them."""
    block = await a_big_plan_block(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockUpdateUseCase, _move(block.ref_id), as_user=bob
        )
