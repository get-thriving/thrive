"""Tests for removing a block of time in a day."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.archive import (
    TimeEventInDayBlockArchiveArgs,
    TimeEventInDayBlockArchiveUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.remove import (
    TimeEventInDayBlockRemoveArgs,
    TimeEventInDayBlockRemoveUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_big_plan_block,
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_block_is_removed_archived_or_not(world: World) -> None:
    """It is gone for good."""
    live = await a_big_plan_block(world)
    archived = await a_big_plan_block(world)
    await world.execute(
        TimeEventInDayBlockArchiveUseCase,
        TimeEventInDayBlockArchiveArgs(ref_id=archived.ref_id),
    )

    for block in (live, archived):
        await world.execute(
            TimeEventInDayBlockRemoveUseCase,
            TimeEventInDayBlockRemoveArgs(ref_id=block.ref_id),
        )

    async with world.uow() as uow:
        for block in (live, archived):
            found = await uow.get_for(TimeEventInDayBlock).load_optional_by_id(
                block.ref_id, allow_archived=True
            )
            assert found is None


async def test_an_events_block_goes_only_with_the_event(world: World) -> None:
    """It is the event's time."""
    event = await an_event_in_day(world, await a_schedule_stream(world))

    with pytest.raises(InputValidationError, match="Cannot remove a linked"):
        await world.execute(
            TimeEventInDayBlockRemoveUseCase,
            TimeEventInDayBlockRemoveArgs(
                ref_id=event.new_time_event_in_day_block.ref_id
            ),
        )


async def test_another_user_cannot_remove_my_block(world: World) -> None:
    """Not without what it is for being shared with them."""
    block = await a_big_plan_block(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockRemoveUseCase,
            TimeEventInDayBlockRemoveArgs(ref_id=block.ref_id),
            as_user=bob,
        )
