"""Tests for finding time plans."""

from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    a_time_plan,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.archive import (
    TimePlanArchiveArgs,
    TimePlanArchiveUseCase,
)
from jupiter.core.apps.time_plans.use_case.change_time_config import (
    TimePlanChangeTimeConfigArgs,
    TimePlanChangeTimeConfigUseCase,
)
from jupiter.core.apps.time_plans.use_case.find import (
    TimePlanFindArgs,
    TimePlanFindResult,
    TimePlanFindUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _find(
    world: World,
    *,
    allow_archived: bool = False,
    include: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> TimePlanFindResult:
    return await world.execute(
        TimePlanFindUseCase,
        TimePlanFindArgs(
            allow_archived=allow_archived,
            include_notes=include,
            include_planning_tasks=include,
            include_life_plan_ref_ids=include,
            include_tags=include,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_time_plans_are_found_bare_by_default(world: World) -> None:
    """With their owner and the access of who asks, nothing else."""
    plan = await a_time_plan(world)

    result = await _find(world)

    [entry] = result.entries
    assert entry.time_plan.ref_id == plan.ref_id
    assert entry.note is None
    assert entry.planning_task is None
    assert entry.tags == []
    assert entry.chapter_ref_ids is None
    assert entry.aspect_ref_ids is None
    assert entry.goal_ref_ids is None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER


async def test_what_hangs_off_them_comes_when_asked(world: World) -> None:
    """Note, planning task, life plan links and tags."""
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    generated = await a_generated_time_plan(world)
    written = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    await dress_up(
        world, time_plan_link(written), contact=False, location=False, note=False
    )
    await world.execute(
        TimePlanChangeTimeConfigUseCase,
        TimePlanChangeTimeConfigArgs(
            ref_id=written.ref_id,
            right_now=UpdateAction.do_nothing(),
            period=UpdateAction.do_nothing(),
            chapter_ref_ids=UpdateAction.change_to([chapter.ref_id]),
            aspect_ref_ids=UpdateAction.change_to([aspect.ref_id]),
            goal_ref_ids=UpdateAction.change_to([goal.ref_id]),
        ),
    )

    result = await _find(world, include=True)

    by_id = {entry.time_plan.ref_id: entry for entry in result.entries}
    assert by_id[generated.ref_id].planning_task is not None
    assert by_id[generated.ref_id].tags == []
    assert by_id[generated.ref_id].aspect_ref_ids == []
    assert by_id[written.ref_id].planning_task is None
    assert [str(tag.name) for tag in by_id[written.ref_id].tags] == ["home"]
    assert by_id[written.ref_id].chapter_ref_ids == [chapter.ref_id]
    assert by_id[written.ref_id].aspect_ref_ids == [aspect.ref_id]
    assert by_id[written.ref_id].goal_ref_ids == [goal.ref_id]
    for entry in result.entries:
        assert entry.note is not None
        assert entry.note.owner == time_plan_link(entry.time_plan)


async def test_without_the_life_plan_no_links_are_found(world: World) -> None:
    """Empty lists, for they were asked for."""
    await a_time_plan(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    [entry] = (await _find(world, include=True)).entries

    assert entry.aspect_ref_ids == []


async def test_archived_time_plans_are_found_when_asked(world: World) -> None:
    """And only the ones asked for when some are."""
    archived = await a_time_plan(world)
    kept = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    other = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-29")
    await world.execute(
        TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=archived.ref_id)
    )

    live = await _find(world)
    everything = await _find(world, allow_archived=True)
    some = await _find(world, filter_ref_ids=[kept.ref_id, archived.ref_id])

    assert {it.time_plan.ref_id for it in live.entries} == {kept.ref_id, other.ref_id}
    assert len(everything.entries) == 3
    assert [it.time_plan.ref_id for it in some.entries] == [kept.ref_id]


async def test_a_shared_time_plan_is_found_by_who_it_is_shared_with(
    world: World,
) -> None:
    """With its owner, and without the owner's life plan, which they cannot see."""
    bob = await another_user(world)
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    shared = await a_time_plan(world)
    await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    await world.execute(
        TimePlanChangeTimeConfigUseCase,
        TimePlanChangeTimeConfigArgs(
            ref_id=shared.ref_id,
            right_now=UpdateAction.do_nothing(),
            period=UpdateAction.do_nothing(),
            chapter_ref_ids=UpdateAction.change_to([chapter.ref_id]),
            aspect_ref_ids=UpdateAction.change_to([aspect.ref_id]),
            goal_ref_ids=UpdateAction.change_to([goal.ref_id]),
        ),
    )
    await invite(world, time_plan_link(shared), bob)

    result = await _find(world, include=True, as_user=bob)

    [entry] = result.entries
    assert entry.time_plan.ref_id == shared.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER
    assert entry.note is not None
    assert entry.aspect_ref_ids == []
    assert entry.chapter_ref_ids == []
    assert entry.goal_ref_ids == []


async def test_nothing_is_found_when_there_are_no_time_plans(world: World) -> None:
    """An empty list."""
    assert (await _find(world, include=True)).entries == []
