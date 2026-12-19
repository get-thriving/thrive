"""Tests for loading a block of whole days."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.testing.builders import a_vacation
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
    TimeEventFullDaysBlockRepository,
)
from jupiter.core.common.sub.time_events.sub.full_days_block.use_case.load import (
    TimeEventFullDaysBlockLoadArgs,
    TimeEventFullDaysBlockLoadUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_full_days,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import EntityNotFoundError


async def _vacation_block(world: World) -> tuple[TimeEventFullDaysBlock, EntityLink]:
    vacation = await a_vacation(world)
    async with world.uow() as uow:
        block = await uow.get(TimeEventFullDaysBlockRepository).load_for_owner(vacation)
    return block, vacation


async def test_a_block_comes_with_what_it_is_for(world: World) -> None:
    """A vacation's with its vacation, an event's with its event."""
    block, vacation = await _vacation_block(world)
    event = await an_event_full_days(world, await a_schedule_stream(world))

    for_vacation = await world.execute(
        TimeEventFullDaysBlockLoadUseCase,
        TimeEventFullDaysBlockLoadArgs(ref_id=block.ref_id, allow_archived=None),
    )
    for_event = await world.execute(
        TimeEventFullDaysBlockLoadUseCase,
        TimeEventFullDaysBlockLoadArgs(
            ref_id=event.new_time_event_full_day_block.ref_id, allow_archived=None
        ),
    )

    assert for_vacation.vacation is not None
    assert for_vacation.vacation.ref_id == vacation.ref_id
    assert for_vacation.schedule_event is None
    assert for_vacation.occasion is None
    assert for_event.schedule_event is not None
    assert for_event.schedule_event.ref_id == event.new_schedule_event_full_days.ref_id
    assert for_event.vacation is None


async def test_an_archived_block_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    block, _ = await _vacation_block(world)
    async with world.uow() as uow:
        await uow.get_for(TimeEventFullDaysBlock).save(
            block.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TimeEventFullDaysBlockLoadUseCase,
            TimeEventFullDaysBlockLoadArgs(ref_id=block.ref_id, allow_archived=False),
        )
    result = await world.execute(
        TimeEventFullDaysBlockLoadUseCase,
        TimeEventFullDaysBlockLoadArgs(ref_id=block.ref_id, allow_archived=True),
    )
    assert result.full_days_block.archived


async def test_another_user_cannot_load_my_block(world: World) -> None:
    """Not without what it is for being shared with them."""
    block, _ = await _vacation_block(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventFullDaysBlockLoadUseCase,
            TimeEventFullDaysBlockLoadArgs(ref_id=block.ref_id, allow_archived=None),
            as_user=bob,
        )
