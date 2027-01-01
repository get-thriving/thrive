"""Tests for creating an initiative."""

from typing import Any

import pytest
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    initiative_link,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_an_initiative_starts_in_the_root_aspect(world: World) -> None:
    """Not started, and with nothing hanging off it."""
    initiative = await an_initiative(
        world,
        is_key=True,
        start_date=InitiativeDate("2027-02"),
        end_date=InitiativeDate("2028-Q3"),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(Initiative).load_by_id(initiative.ref_id)
    assert stored == initiative
    assert stored.status == InitiativeStatus.NOT_STARTED
    assert stored.is_key is True
    assert stored.start_date == InitiativeDate("2027-02")
    assert stored.end_date == InitiativeDate("2028-Q3")
    assert stored.aspect_ref_id == (await the_root_aspect(world)).ref_id
    left = await what_hangs_off(world, initiative_link(initiative))
    assert all(found == [] for found in left.values()), left


async def test_an_initiative_goes_where_it_is_put_in_the_life_plan(
    world: World,
) -> None:
    """An aspect, and a chapter and a goal of that aspect."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    initiative = await an_initiative(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert initiative.aspect_ref_id == aspect.ref_id
    assert initiative.chapter_ref_id == chapter.ref_id
    assert initiative.goal_ref_id == goal.ref_id


async def test_a_chapter_or_goal_of_another_aspect_is_refused(world: World) -> None:
    """They must belong to the initiative's aspect, the root one by default."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await an_initiative(world, chapter_ref_id=chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await an_initiative(world, goal_ref_id=goal.ref_id)


async def test_an_aspect_of_somebody_else_is_refused(world: World) -> None:
    """An initiative goes only in the life plan of its user."""
    bob = await another_user(world)
    aspect = await an_aspect(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_initiative(world, aspect_ref_id=aspect.ref_id, as_user=bob)


@pytest.mark.parametrize("field", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_a_life_plan_there_is_nowhere_to_put_it(
    world: World, field: str
) -> None:
    """Any life plan link is refused, but an initiative is still made without one."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)
    link: dict[str, Any] = {field: EntityId("1")}

    with pytest.raises(UnavailableForContextError):
        await an_initiative(world, **link)
    initiative = await an_initiative(world)

    assert initiative.goal_ref_id is None


async def test_without_initiatives_none_is_made(world: World) -> None:
    """The feature is off for the workspace."""
    await world.set_workspace_feature(WorkspaceFeature.INITIATIVES, False)

    with pytest.raises(UnavailableForContextError):
        await an_initiative(world)
