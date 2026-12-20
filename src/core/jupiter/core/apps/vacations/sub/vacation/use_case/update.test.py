"""Tests for updating a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.apps.vacations.sub.vacation.use_case.update import (
    VacationUpdateArgs,
    VacationUpdateUseCase,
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
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.update_action import UpdateAction


def _move(
    ref_id: EntityId, start_date: str | None = None, end_date: str | None = None
) -> VacationUpdateArgs:
    def change(raw: str | None) -> UpdateAction[ADate]:
        if raw is None:
            return UpdateAction.do_nothing()
        return UpdateAction.change_to(ADate.from_str(raw))

    return VacationUpdateArgs(
        ref_id=ref_id,
        name=UpdateAction.do_nothing(),
        start_date=change(start_date),
        end_date=change(end_date),
    )


async def test_moving_a_vacation_moves_its_days(world: World) -> None:
    """Its block of days follows."""
    created = await a_vacation(world, start_date="2026-07-01", end_date="2026-07-10")

    result = await world.execute(
        VacationUpdateUseCase,
        _move(created.new_vacation.ref_id, "2026-08-01", "2026-08-03"),
    )

    async with world.uow() as uow:
        block = await uow.get_for(TimeEventFullDaysBlock).load_by_id(
            created.new_time_event_block.ref_id
        )
    assert result.updated_vacation.start_date == ADate.from_str("2026-08-01")
    assert result.updated_vacation.end_date == ADate.from_str("2026-08-03")
    assert block == result.updated_time_event_full_days_block
    assert block.start_date == ADate.from_str("2026-08-01")
    assert block.duration_days == 3


async def test_a_vacation_is_renamed(world: World) -> None:
    """Its days stay as they were."""
    created = await a_vacation(world)

    result = await world.execute(
        VacationUpdateUseCase,
        VacationUpdateArgs(
            ref_id=created.new_vacation.ref_id,
            name=UpdateAction.change_to(VacationName("Mountains")),
            start_date=UpdateAction.do_nothing(),
            end_date=UpdateAction.do_nothing(),
        ),
    )

    assert str(result.updated_vacation.name) == "Mountains"
    assert result.updated_time_event_full_days_block.duration_days == 10


async def test_a_vacation_cannot_end_before_it_starts(world: World) -> None:
    """Nothing changes."""
    created = await a_vacation(world, start_date="2026-07-01", end_date="2026-07-10")

    with pytest.raises(InputValidationError):
        await world.execute(
            VacationUpdateUseCase,
            _move(created.new_vacation.ref_id, start_date="2026-07-11"),
        )


async def test_a_vacation_without_its_days_is_not_updated(world: World) -> None:
    """Every vacation has a block of days; one without is broken."""
    created = await a_vacation(world)
    async with world.uow() as uow:
        await uow.get_for(TimeEventFullDaysBlock).remove(
            world.domain_context(), created.new_time_event_block.ref_id
        )

    with pytest.raises(EntityNotFoundError, match="time event block"):
        await world.execute(
            VacationUpdateUseCase, _move(created.new_vacation.ref_id, "2026-08-01")
        )


async def test_a_writer_updates_it_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    created = await a_vacation(world)
    link = vacation_link(created.new_vacation)
    await invite(world, link, bob, level=AccessLevel.READER)
    await invite(world, link, grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            VacationUpdateUseCase,
            _move(created.new_vacation.ref_id, end_date="2026-07-12"),
            as_user=bob,
        )
    result = await world.execute(
        VacationUpdateUseCase,
        _move(created.new_vacation.ref_id, end_date="2026-07-12"),
        as_user=grace,
    )
    assert result.updated_vacation.end_date == ADate.from_str("2026-07-12")
