"""Tests for loading a big plan with what hangs off it."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.load import BigPlanLoadService
from jupiter.core.apps.big_plans.stats import BigPlanStatsRepository
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.common.sub.inbox_tasks.use_case.update import (
    InboxTaskUpdateArgs,
    InboxTaskUpdateUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction


async def _load(world: World, big_plan: BigPlan, **options: Any) -> Any:
    async with world.uow() as uow:
        return await BigPlanLoadService().do_it(
            uow, world.workspace_ref_id, big_plan, **options
        )


async def _archive_task(world: World, task: InboxTask) -> None:
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )


async def _finish_task(world: World, task: InboxTask) -> None:
    no_change: dict[str, UpdateAction[Any]] = {
        field: UpdateAction.do_nothing()
        for field in ("name", "is_key", "eisen", "difficulty")
    }
    await world.execute(
        InboxTaskUpdateUseCase,
        InboxTaskUpdateArgs(
            ref_id=task.ref_id,
            status=UpdateAction.change_to(InboxTaskStatus.DONE),
            actionable_date=UpdateAction.do_nothing(),
            due_date=UpdateAction.do_nothing(),
            **no_change,
        ),
    )


async def test_a_bare_big_plan_is_loaded(world: World) -> None:
    """In the root aspect, with nothing hanging off it, nor an access status."""
    big_plan = await a_big_plan(world)

    result = await _load(world, big_plan)

    assert result.big_plan == big_plan
    assert result.aspect == await the_root_aspect(world)
    assert (result.chapter, result.goal, result.location, result.note) == (
        None,
        None,
        None,
        None,
    )
    assert (result.milestones, result.inbox_tasks, result.tags, result.contacts) == (
        [],
        [],
        [],
        [],
    )
    assert result.time_event_blocks == []
    assert result.inbox_tasks_total_cnt == 0
    assert result.inbox_tasks_page_size == 1
    assert (
        result.stats.all_inbox_tasks_cnt,
        result.stats.completed_inbox_tasks_cnt,
    ) == (
        0,
        0,
    )
    assert result.publish_entity is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_big_plan_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its life plan, milestones, tasks, time blocks, links, note and publishing."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    big_plan, milestone = await a_dressed_up_big_plan(world)
    async with world.uow() as uow:
        big_plan = await uow.get_for(BigPlan).save(
            big_plan.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.do_nothing(),
                aspect_ref_id=UpdateAction.change_to(aspect.ref_id),
                chapter_ref_id=UpdateAction.change_to(chapter.ref_id),
                goal_ref_id=UpdateAction.change_to(goal.ref_id),
                is_key=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
                dependency_ref_ids=UpdateAction.do_nothing(),
            )
        )
    task = await a_big_plan_task(world, big_plan)

    result = await _load(world, big_plan, user_ref_id=world.user_ref_id)

    assert (result.aspect, result.chapter, result.goal) == (aspect, chapter, goal)
    assert result.milestones == [milestone]
    assert [it.ref_id for it in result.inbox_tasks] == [task.ref_id]
    assert result.stats.all_inbox_tasks_cnt == 1
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.note is not None
    assert len(result.time_event_blocks) == 1
    assert result.publish_entity is not None
    assert result.access_status is not None


async def test_its_publishing_can_be_left_out(world: World) -> None:
    """As a public page does, which has no use for it."""
    big_plan, _ = await a_dressed_up_big_plan(world)

    result = await _load(world, big_plan, include_publish_entity=False)

    assert result.publish_entity is None


async def test_archived_tasks_come_only_when_asked(world: World) -> None:
    """With archived big plans, as their tasks are archived with them."""
    big_plan = await a_big_plan(world)
    kept = await a_big_plan_task(world, big_plan)
    gone = await a_big_plan_task(world, big_plan)
    await _archive_task(world, gone)

    without = await _load(world, big_plan)
    with_archived = await _load(world, big_plan, allow_archived=True)

    assert [it.ref_id for it in without.inbox_tasks] == [kept.ref_id]
    assert {it.ref_id for it in with_archived.inbox_tasks} == {
        kept.ref_id,
        gone.ref_id,
    }


async def test_paged_tasks_count_all_those_the_pages_hold(world: World) -> None:
    """Archived ones too, as the pages show them."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    gone = await a_big_plan_task(world, big_plan)
    await _archive_task(world, gone)

    result = await _load(world, big_plan, paginate_inbox_tasks=True)

    assert len(result.inbox_tasks) == 2
    assert result.inbox_tasks_total_cnt == 2
    assert result.inbox_tasks_page_size == InboxTaskRepository.PAGE_SIZE


async def test_the_pages_start_where_asked(world: World) -> None:
    """Newest first."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    await a_big_plan_task(world, big_plan)

    result = await _load(
        world, big_plan, paginate_inbox_tasks=True, inbox_task_retrieve_offset=1
    )

    assert len(result.inbox_tasks) == 1
    assert result.inbox_tasks_total_cnt == 2


async def test_active_tasks_leave_the_done_ones_out(world: World) -> None:
    """Unless they were done since a given time."""
    big_plan = await a_big_plan(world)
    to_do = await a_big_plan_task(world, big_plan)
    done = await a_big_plan_task(world, big_plan)
    await _finish_task(world, done)

    active = await _load(world, big_plan, only_active_inbox_tasks=True)
    recent = await _load(
        world,
        big_plan,
        only_active_inbox_tasks=True,
        inbox_tasks_completed_after=DEFAULT_TEST_TIME.add_minutes(-60),
    )
    later: Timestamp = DEFAULT_TEST_TIME.add_minutes(60)
    too_late = await _load(
        world, big_plan, only_active_inbox_tasks=True, inbox_tasks_completed_after=later
    )

    assert [it.ref_id for it in active.inbox_tasks] == [to_do.ref_id]
    assert {it.ref_id for it in recent.inbox_tasks} == {to_do.ref_id, done.ref_id}
    assert recent.inbox_tasks_total_cnt == 2
    assert [it.ref_id for it in too_late.inbox_tasks] == [to_do.ref_id]


async def test_a_big_plan_without_stats_is_not_loaded(world: World) -> None:
    """Every big plan is made with them."""
    big_plan = await a_big_plan(world)
    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).remove(big_plan.ref_id)

    with pytest.raises(Exception, match="Stats not found"):
        await _load(world, big_plan)
