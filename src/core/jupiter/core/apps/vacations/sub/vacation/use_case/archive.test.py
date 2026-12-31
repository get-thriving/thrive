"""Tests for archiving a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_vacation_is_archived_with_all_it_owns(world: World) -> None:
    """Its days, note and links go with it."""
    created = await a_vacation(world)
    link = vacation_link(created.new_vacation)
    await dress_up(world, link, publish=True)

    await world.execute(
        VacationArchiveUseCase, VacationArchiveArgs(ref_id=created.new_vacation.ref_id)
    )

    async with world.uow() as uow:
        vacation = await uow.get_for(Vacation).load_by_id(
            created.new_vacation.ref_id, allow_archived=True
        )
        block = await uow.get_for(TimeEventFullDaysBlock).load_by_id(
            created.new_time_event_block.ref_id, allow_archived=True
        )
    assert vacation.archived
    assert vacation.archival_reason == JupiterArchivalReason.USER.value
    assert block.archived
    hanging = await what_hangs_off(world, link)
    assert hanging["contact_links"] == [True]
    assert all(all(archived) for archived in hanging.values())


async def test_a_reader_cannot_archive_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    created = await a_vacation(world)
    await invite(
        world, vacation_link(created.new_vacation), bob, level=AccessLevel.READER
    )

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            VacationArchiveUseCase,
            VacationArchiveArgs(ref_id=created.new_vacation.ref_id),
            as_user=bob,
        )
