"""Tests for changing the life plan itself."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.remove import (
    MilestoneRemoveArgs,
    MilestoneRemoveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_milestone,
    an_aspect,
    the_life_plan,
)
from jupiter.core.apps.life_plan.use_case.update import (
    LifePlanUpdateArgs,
    LifePlanUpdateResult,
    LifePlanUpdateUseCase,
)
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World, *, birthday: Birthday | None = None, birth_year: int | None = None
) -> LifePlanUpdateResult:
    return await world.execute(
        LifePlanUpdateUseCase,
        LifePlanUpdateArgs(
            birthday=(
                UpdateAction.change_to(birthday)
                if birthday
                else UpdateAction.do_nothing()
            ),
            birth_year=(
                UpdateAction.change_to(BirthYear.build(birth_year))
                if birth_year
                else UpdateAction.do_nothing()
            ),
        ),
    )


async def test_a_life_can_start_earlier(world: World) -> None:
    """And so end earlier."""
    result = await _update(world, birthday=Birthday.build(1, 3), birth_year=1988)

    assert result.updated_life_plan.birthday_date == ADate.from_str("1988-03-01")
    assert (await the_life_plan(world)).birthday_date == ADate.from_str("1988-03-01")


async def test_the_same_birthday_moves_no_milestone(world: World) -> None:
    """Nor does any other change."""
    before = await _milestone_dates(world)
    birthday_date = (await the_life_plan(world)).birthday_date

    result = await _update(
        world,
        birthday=Birthday.build(birthday_date.day, birthday_date.month),
        birth_year=birthday_date.year,
    )

    assert result.updated_life_plan.birthday_date == birthday_date
    assert await _milestone_dates(world) == before


async def _milestone_dates(world: World) -> dict[str, str]:
    life_plan = await the_life_plan(world)
    async with world.uow() as uow:
        milestones = await uow.get_for(Milestone).find_all(life_plan.ref_id)
    return {str(m.name): str(m.date) for m in milestones}


async def test_the_birth_moves_with_the_birthday(world: World) -> None:
    """Later or earlier; the other milestones stay where they are."""
    work = await an_aspect(world, "Work")
    await a_milestone(world, work, "Graduation", "2012-06-30")

    later = await _update(world, birth_year=1995)
    after_later = await _milestone_dates(world)
    await _update(world, birthday=Birthday.build(1, 3), birth_year=1988)

    assert later.updated_life_plan.birthday_date == ADate.from_str("1995-06-15")
    assert after_later == {"Birth": "1995-06-15", "Graduation": "2012-06-30"}
    assert await _milestone_dates(world) == {
        "Birth": "1988-03-01",
        "Graduation": "2012-06-30",
    }


async def test_a_life_cannot_start_after_its_milestones(world: World) -> None:
    """Nor after its chapters start; nothing changes."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")

    with pytest.raises(InputValidationError):
        await _update(world, birth_year=2013)
    await world.execute(
        MilestoneRemoveUseCase, MilestoneRemoveArgs(ref_id=graduation.ref_id)
    )
    await a_chapter(world, work, "School", start=PartialDate.from_absolute_y(1996))

    with pytest.raises(InputValidationError):
        await _update(world, birth_year=2000)
    assert (await the_life_plan(world)).birthday_date == ADate.from_str("1990-06-15")
    assert (await _milestone_dates(world))["Birth"] == "1990-06-15"


async def test_a_life_cannot_end_before_its_milestones(world: World) -> None:
    """Nor before its chapters end."""
    work = await an_aspect(world, "Work")
    retirement = await a_milestone(world, work, "Retirement", "2088-06-30")

    with pytest.raises(InputValidationError):
        await _update(world, birth_year=1985)

    async with world.uow() as uow:
        await uow.get_for(Milestone).save(
            retirement.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                date=UpdateAction.change_to(ADate.from_str("2050-06-30")),
                aspect_ref_id=UpdateAction.do_nothing(),
            )
        )
    await a_chapter(world, work, "Old age", start=PartialDate.from_absolute_y(2080))
    await a_chapter(world, work, "Late", end=PartialDate.from_absolute_y(2088))

    with pytest.raises(InputValidationError):
        await _update(world, birth_year=1985)
    assert (await the_life_plan(world)).birthday_date == ADate.from_str("1990-06-15")


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, birth_year=1988)
