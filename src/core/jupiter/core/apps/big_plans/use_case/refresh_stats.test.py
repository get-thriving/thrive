"""Tests for working out the stats of a big plan again."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.stats import BigPlanStats, BigPlanStatsRepository
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.big_plans.use_case.refresh_stats import (
    BigPlanRefreshStatsArgs,
    BigPlanRefreshStatsUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _skew_stats(world: World, big_plan_ref_id: EntityId) -> None:
    """Counts that disagree with the tasks there are."""
    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).save(
            BigPlanStats.new_stats_for_big_plan(
                make_domain_context(),
                big_plan_ref_id=big_plan_ref_id,
                all_inbox_tasks_cnt=7,
                completed_inbox_tasks_cnt=7,
            )
        )


async def _counts(world: World, big_plan_ref_id: EntityId) -> tuple[int, int]:
    async with world.uow() as uow:
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan_ref_id
        )
    assert stats is not None
    return stats.all_inbox_tasks_cnt, stats.completed_inbox_tasks_cnt


async def _a_big_plan_with_one_of_two_tasks_done(world: World) -> BigPlan:
    """With stats that say otherwise."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    done = await a_big_plan_task(world, big_plan)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            done.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(InboxTaskStatus.DONE),
                is_key=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
            )
        )
    await _skew_stats(world, big_plan.ref_id)
    return big_plan


async def test_the_stats_are_counted_again_from_the_tasks(world: World) -> None:
    """All of them, and those done."""
    big_plan = await _a_big_plan_with_one_of_two_tasks_done(world)

    await world.execute(
        BigPlanRefreshStatsUseCase, BigPlanRefreshStatsArgs(ref_id=big_plan.ref_id)
    )

    assert await _counts(world, big_plan.ref_id) == (2, 1)


async def test_a_writer_refreshes_a_shared_big_plan(world: World) -> None:
    """In the owner's workspace, where the big plan and its tasks are."""
    bob = await another_user(world)
    shared = await _a_big_plan_with_one_of_two_tasks_done(world)
    unrelated = await a_big_plan(world, "Unrelated")
    await _skew_stats(world, unrelated.ref_id)
    await invite(world, big_plan_link(shared), bob, level=AccessLevel.WRITER)

    await world.execute(
        BigPlanRefreshStatsUseCase,
        BigPlanRefreshStatsArgs(ref_id=shared.ref_id),
        as_user=bob,
    )

    assert await _counts(world, shared.ref_id) == (2, 1)
    assert await _counts(world, unrelated.ref_id) == (7, 7)


async def test_a_reader_cannot_refresh_them(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanRefreshStatsUseCase,
            BigPlanRefreshStatsArgs(ref_id=big_plan.ref_id),
            as_user=bob,
        )
