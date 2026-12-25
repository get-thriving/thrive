"""Tests for loading a vacation with what hangs off it."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.service.load import VacationLoadService
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_bare_vacation_is_loaded_with_its_days(world: World) -> None:
    """And nothing else, nor an access status when no one asks."""
    created = await a_vacation(world)

    async with world.uow() as uow:
        result = await VacationLoadService().do_it(
            uow, world.workspace_ref_id, created.new_vacation
        )

    assert result.vacation == created.new_vacation
    assert result.time_event_block == created.new_time_event_block
    assert result.note is None
    assert result.publish_entity is None
    assert (result.tags, result.contacts, result.locations) == ([], [], [])
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_vacation_is_loaded_with_all_that_hangs_off_it(world: World) -> None:
    """Tags, contacts, locations, its note, its publishing, and the asker's access."""
    created = await a_vacation(world)
    link = vacation_link(created.new_vacation)
    await dress_up(world, link)
    published = await publish_entity(world, link)

    async with world.uow() as uow:
        result = await VacationLoadService().do_it(
            uow,
            world.workspace_ref_id,
            created.new_vacation,
            user_ref_id=world.user_ref_id,
        )

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert [str(location.name) for location in result.locations] == ["Big Ben"]
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_a_vacation_without_its_days_is_not_loaded(world: World) -> None:
    """Every vacation has a block of days; one without is broken."""
    created = await a_vacation(world)
    async with world.uow() as uow:
        await uow.get_for(TimeEventFullDaysBlock).remove(
            world.domain_context(), created.new_time_event_block.ref_id
        )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError, match="time event block"):
            await VacationLoadService().do_it(
                uow, world.workspace_ref_id, created.new_vacation
            )


async def test_an_archived_vacation_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """It is read again, as it is now."""
    created = await a_vacation(world)
    await world.execute(
        VacationArchiveUseCase,
        VacationArchiveArgs(ref_id=created.new_vacation.ref_id),
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await VacationLoadService().do_it(
                uow, world.workspace_ref_id, created.new_vacation
            )
        result = await VacationLoadService().do_it(
            uow, world.workspace_ref_id, created.new_vacation, allow_archived=True
        )
    assert result.vacation.archived
