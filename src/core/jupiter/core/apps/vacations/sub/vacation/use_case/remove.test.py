"""Tests for removing a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.vacations.sub.vacation.use_case.remove import (
    VacationRemoveArgs,
    VacationRemoveUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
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
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_vacation_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing of it is left: not its days, note or links."""
    created = await a_vacation(world)
    link = vacation_link(created.new_vacation)
    await dress_up(world, link, publish=True)

    await world.execute(
        VacationRemoveUseCase, VacationRemoveArgs(ref_id=created.new_vacation.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Vacation).load_by_id(
                created.new_vacation.ref_id, allow_archived=True
            )
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(TimeEventFullDaysBlock).load_by_id(
                created.new_time_event_block.ref_id, allow_archived=True
            )
    hanging = await what_hangs_off(world, link)
    assert all(found == [] for found in hanging.values())


async def test_a_reader_cannot_remove_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    created = await a_vacation(world)
    await invite(
        world, vacation_link(created.new_vacation), bob, level=AccessLevel.READER
    )

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            VacationRemoveUseCase,
            VacationRemoveArgs(ref_id=created.new_vacation.ref_id),
            as_user=bob,
        )
