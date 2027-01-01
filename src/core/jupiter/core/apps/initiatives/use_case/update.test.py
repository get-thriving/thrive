"""Tests for changing an initiative."""

import pytest
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.use_case.archive import (
    InitiativeMeasureArchiveArgs,
    InitiativeMeasureArchiveUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    change_initiative,
)
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    drop_status,
    invite,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_the_owner_changes_their_initiative(world: World) -> None:
    """And it is stored."""
    initiative = await an_initiative(world)

    updated = await change_initiative(
        world,
        initiative,
        name=InitiativeName("Be healthy"),
        status=InitiativeStatus.IN_PROGRESS,
        end_date=InitiativeDate("2028-Q2"),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(Initiative).load_by_id(initiative.ref_id)
    assert stored == updated
    assert stored.name == InitiativeName("Be healthy")
    assert stored.status == InitiativeStatus.IN_PROGRESS
    assert stored.working_time is not None
    assert stored.end_date == InitiativeDate("2028-Q2")
    assert stored.start_date == initiative.start_date


async def test_an_initiative_moves_in_the_life_plan(world: World) -> None:
    """To an aspect with its chapter and goal, and out of each on its own."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    initiative = await an_initiative(world)

    moved = await change_initiative(
        world,
        initiative,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    without_goal = await change_initiative(world, initiative, goal_ref_id=None)
    without_chapter = await change_initiative(
        world, initiative, chapter_ref_id=None, goal_ref_id=goal.ref_id
    )

    assert (moved.aspect_ref_id, moved.chapter_ref_id, moved.goal_ref_id) == (
        aspect.ref_id,
        chapter.ref_id,
        goal.ref_id,
    )
    assert (without_goal.chapter_ref_id, without_goal.goal_ref_id) == (
        chapter.ref_id,
        None,
    )
    assert (without_chapter.chapter_ref_id, without_chapter.goal_ref_id) == (
        None,
        goal.ref_id,
    )


async def test_a_chapter_or_goal_must_be_of_the_aspect(world: World) -> None:
    """The one the initiative is in."""
    initiative = await an_initiative(world)
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await change_initiative(world, initiative, chapter_ref_id=chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await change_initiative(world, initiative, goal_ref_id=goal.ref_id)


async def test_what_it_keeps_must_be_of_the_aspect_it_moves_to(world: World) -> None:
    """Its chapter and goal are not left behind in the old one."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    initiative = await an_initiative(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    root = await the_root_aspect(world)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await change_initiative(world, initiative, aspect_ref_id=root.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await change_initiative(
            world, initiative, aspect_ref_id=root.ref_id, chapter_ref_id=None
        )
    moved = await change_initiative(
        world,
        initiative,
        aspect_ref_id=root.ref_id,
        chapter_ref_id=None,
        goal_ref_id=None,
    )

    assert moved.aspect_ref_id == root.ref_id


@pytest.mark.parametrize("field", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_a_life_plan_it_cannot_be_moved_in_one(
    world: World, field: str
) -> None:
    """But it can be taken out of a chapter and a goal."""
    initiative = await an_initiative(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await change_initiative(world, initiative, **{field: EntityId("1")})
    await change_initiative(world, initiative, chapter_ref_id=None, goal_ref_id=None)


async def test_a_stranger_cannot_change_it(world: World) -> None:
    """It is its owner's alone."""
    bob = await another_user(world)
    initiative = await an_initiative(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await change_initiative(
            world, initiative, name=InitiativeName("Mine"), as_user=bob
        )


async def test_the_dates_cannot_leave_a_target_outside(world: World) -> None:
    """They are refused with the names of what is in the way."""
    initiative = await an_initiative(world)
    measures = [
        await a_measure(
            world,
            initiative,
            metric_link(await a_metric(world, name)),
            InitiativeMetricTarget.new(
                InitiativeTargetSide.AT_LEAST, checkpoints((50, date), (60, None))
            ),
        )
        for name, date in (
            ("Weight", "2027-09-01"),
            ("Steps", "2027-03-01"),
            ("Sleep", "2027-10-01"),
        )
    ]

    with pytest.raises(InputValidationError, match="first: Weight, Sleep$"):
        await change_initiative(world, initiative, end_date=InitiativeDate("2027-Q2"))
    for measure in (measures[0], measures[2]):
        await world.execute(
            InitiativeMeasureArchiveUseCase,
            InitiativeMeasureArchiveArgs(ref_id=measure.ref_id),
        )
    updated = await change_initiative(
        world, initiative, end_date=InitiativeDate("2027-Q2")
    )

    assert updated.end_date == InitiativeDate("2027-Q2")
    with pytest.raises(InputValidationError, match="first: Steps$"):
        await change_initiative(
            world,
            initiative,
            start_date=InitiativeDate("2027-Q2"),
        )


async def test_what_a_user_can_no_longer_see_is_not_named(world: World) -> None:
    """Though it is still in the way."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob)
    initiative = await an_initiative(world, as_user=bob)
    await a_measure(
        world,
        initiative,
        metric_link(metric),
        InitiativeMetricTarget.new(
            InitiativeTargetSide.AT_LEAST, checkpoints((50, "2027-09-01"))
        ),
        as_user=bob,
    )
    await drop_status(world, metric_link(metric), bob)

    with pytest.raises(InputValidationError, match="something you can no longer see"):
        await change_initiative(
            world, initiative, end_date=InitiativeDate("2027-Q2"), as_user=bob
        )
