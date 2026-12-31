"""Tests for loading a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.sub.vacation.use_case.load import (
    VacationLoadArgs,
    VacationLoadUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_vacation_is_loaded_with_its_days_and_access(world: World) -> None:
    """And its owner."""
    created = await a_vacation(world)

    result = await world.execute(
        VacationLoadUseCase,
        VacationLoadArgs(ref_id=created.new_vacation.ref_id, allow_archived=None),
    )

    assert result.vacation == created.new_vacation
    assert result.time_event_block == created.new_time_event_block
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_vacation_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """With its archived days."""
    created = await a_vacation(world)
    await world.execute(
        VacationArchiveUseCase, VacationArchiveArgs(ref_id=created.new_vacation.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            VacationLoadUseCase,
            VacationLoadArgs(ref_id=created.new_vacation.ref_id, allow_archived=False),
        )
    result = await world.execute(
        VacationLoadUseCase,
        VacationLoadArgs(ref_id=created.new_vacation.ref_id, allow_archived=True),
    )
    assert result.vacation.archived
    assert result.time_event_block.archived


async def test_another_user_loads_my_vacation_once_shared(world: World) -> None:
    """With the access they were given."""
    bob = await another_user(world)
    created = await a_vacation(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            VacationLoadUseCase,
            VacationLoadArgs(ref_id=created.new_vacation.ref_id, allow_archived=None),
            as_user=bob,
        )

    await invite(world, vacation_link(created.new_vacation), bob)
    result = await world.execute(
        VacationLoadUseCase,
        VacationLoadArgs(ref_id=created.new_vacation.ref_id, allow_archived=None),
        as_user=bob,
    )
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
