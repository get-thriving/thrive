"""Tests for archiving a block of time in a day."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.archive import (
    TimeEventInDayBlockArchiveArgs,
    TimeEventInDayBlockArchiveUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_big_plan_block,
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_block_is_archived(world: World) -> None:
    """And handed back so."""
    block = await a_big_plan_block(world)

    result = await world.execute(
        TimeEventInDayBlockArchiveUseCase,
        TimeEventInDayBlockArchiveArgs(ref_id=block.ref_id),
    )

    assert result.archived_time_event_in_day_block.ref_id == block.ref_id
    assert result.archived_time_event_in_day_block.archived


async def test_an_events_block_goes_only_with_the_event(world: World) -> None:
    """It is the event's time."""
    event = await an_event_in_day(world, await a_schedule_stream(world))

    with pytest.raises(InputValidationError, match="Cannot archive a linked"):
        await world.execute(
            TimeEventInDayBlockArchiveUseCase,
            TimeEventInDayBlockArchiveArgs(
                ref_id=event.new_time_event_in_day_block.ref_id
            ),
        )


async def test_another_user_cannot_archive_my_block(world: World) -> None:
    """Not without what it is for being shared with them."""
    block = await a_big_plan_block(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockArchiveUseCase,
            TimeEventInDayBlockArchiveArgs(ref_id=block.ref_id),
            as_user=bob,
        )
