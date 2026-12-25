"""Tests for putting a todo in the calendar."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_todo_task import (
    TimeEventInDayBlockCreateForTodoTaskArgs,
    TimeEventInDayBlockCreateForTodoTaskUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def _args(owner_ref_id: EntityId) -> TimeEventInDayBlockCreateForTodoTaskArgs:
    return TimeEventInDayBlockCreateForTodoTaskArgs(
        todo_task_ref_id=owner_ref_id,
        start_date=ADate.from_str("2026-06-16"),
        start_time_in_day=TimeInDay.from_parts(14, 30),
        duration_mins=45,
        buffer_before_mins=5,
        buffer_after_mins=None,
    )


async def test_a_block_is_made_for_it(world: World) -> None:
    """At the time asked, in the workspace's time events."""
    owner_ref_id = (await a_todo_task(world)).owner.ref_id

    result = await world.execute(
        TimeEventInDayBlockCreateForTodoTaskUseCase, _args(owner_ref_id)
    )

    async with world.uow() as uow:
        stored = await uow.get_for(TimeEventInDayBlock).load_by_id(
            result.new_time_event.ref_id
        )
    assert stored.owner.the_type == NamedEntityTag.TODO_TASK.value
    assert stored.owner.ref_id == owner_ref_id
    assert stored.start_date == ADate.from_str("2026-06-16")
    assert stored.start_time_in_day == TimeInDay.from_parts(14, 30)
    assert (stored.duration_mins, stored.buffer_before_mins) == (45, 5)


async def test_another_user_cannot_put_mine_in_their_calendar(world: World) -> None:
    """Not without it being shared with them."""
    owner_ref_id = (await a_todo_task(world)).owner.ref_id
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockCreateForTodoTaskUseCase,
            _args(owner_ref_id),
            as_user=bob,
        )
