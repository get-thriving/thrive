"""What the big plan, stats and milestone repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.big_plans.root import BigPlan, BigPlanRepository
from jupiter.core.apps.big_plans.stats import BigPlanStats, BigPlanStatsRepository
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.sub.milestones.root import (
    BigPlanMilestone,
    BigPlanMilestoneAlreadyExistsForDateError,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, a_milestone
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from jupiter.framework.update_action import UpdateAction


async def repositories_are(
    world: World, big_plans: type, stats: type, milestones: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(BigPlan), big_plans)
        assert isinstance(uow.get(BigPlanStatsRepository), stats)
        assert isinstance(uow.get_for(BigPlanMilestone), milestones)


async def _finished_on(
    world: World,
    name: str,
    day: str,
    status: BigPlanStatus = BigPlanStatus.DONE,
    archival_reason: JupiterArchivalReason | None = None,
) -> BigPlan:
    """A big plan, finished at noon of a day, and maybe archived."""
    big_plan = await a_big_plan(world, name)
    ctx = make_domain_context(
        ADate.from_str(day).to_timestamp_at_start_of_day().add_minutes(12 * 60)
    )
    big_plan = big_plan.update(
        ctx,
        name=UpdateAction.do_nothing(),
        status=UpdateAction.change_to(status),
        aspect_ref_id=UpdateAction.do_nothing(),
        chapter_ref_id=UpdateAction.do_nothing(),
        goal_ref_id=UpdateAction.do_nothing(),
        is_key=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
        dependency_ref_ids=UpdateAction.do_nothing(),
    )
    if archival_reason is not None:
        big_plan = big_plan.mark_archived(ctx, archival_reason)
    async with world.uow() as uow:
        return await uow.get_for(BigPlan).save(big_plan)


async def _completed_in_june(
    world: World,
    allow_archived: bool | JupiterArchivalReason | list[JupiterArchivalReason],
    exclude: list[EntityId] | None = None,
) -> list[str]:
    async with world.uow() as uow:
        collection = await uow.get_for(BigPlanCollection).load_by_parent(
            world.workspace_ref_id
        )
        found = await uow.get(BigPlanRepository).find_completed_in_range(
            collection.ref_id,
            allow_archived=allow_archived,
            filter_start_completed_date=ADate.from_str("2026-06-01"),
            filter_end_completed_date=ADate.from_str("2026-06-30"),
            filter_exclude_ref_ids=exclude,
        )
    return sorted(str(big_plan.name) for big_plan in found)


async def completed_big_plans_are_found_by_when_they_ended(world: World) -> None:
    """Done or not done, from the first day to the end of the last one."""
    await _finished_on(world, "First day", "2026-06-01")
    await _finished_on(world, "Last day", "2026-06-30")
    await _finished_on(world, "Given up", "2026-06-10", BigPlanStatus.NOT_DONE)
    await _finished_on(world, "In May", "2026-05-31")
    await _finished_on(world, "In July", "2026-07-01")
    await _finished_on(world, "Still going", "2026-06-10", BigPlanStatus.IN_PROGRESS)
    await a_big_plan(world, "Not started")

    assert await _completed_in_june(world, allow_archived=False) == [
        "First day",
        "Given up",
        "Last day",
    ]


async def completed_big_plans_can_leave_some_out(world: World) -> None:
    """By their ids."""
    first = await _finished_on(world, "First day", "2026-06-01")
    await _finished_on(world, "Last day", "2026-06-30")

    assert await _completed_in_june(
        world, allow_archived=False, exclude=[first.ref_id]
    ) == ["Last day"]


async def archived_completed_big_plans_are_found_as_asked(world: World) -> None:
    """All of them, those archived for some reasons, or none."""
    await _finished_on(world, "Kept", "2026-06-10")
    await _finished_on(
        world, "By hand", "2026-06-10", archival_reason=JupiterArchivalReason.USER
    )
    await _finished_on(
        world, "Cleaned up", "2026-06-10", archival_reason=JupiterArchivalReason.GC
    )

    assert await _completed_in_june(world, allow_archived=False) == ["Kept"]
    assert await _completed_in_june(world, allow_archived=True) == [
        "By hand",
        "Cleaned up",
        "Kept",
    ]
    assert await _completed_in_june(world, allow_archived=JupiterArchivalReason.GC) == [
        "Cleaned up",
        "Kept",
    ]
    assert await _completed_in_june(
        world,
        allow_archived=[JupiterArchivalReason.USER, JupiterArchivalReason.SYNC],
    ) == ["By hand", "Kept"]


async def _counts(world: World, big_plan_ref_id: EntityId) -> tuple[int, int]:
    async with world.uow() as uow:
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan_ref_id
        )
    assert stats is not None
    return stats.all_inbox_tasks_cnt, stats.completed_inbox_tasks_cnt


async def stats_count_inbox_tasks_as_they_come_and_go(world: World) -> None:
    """Added, done, undone and removed, done or not."""
    big_plan = await a_big_plan(world)
    stats_of = big_plan.ref_id

    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).mark_add_inbox_task(stats_of)
        await uow.get(BigPlanStatsRepository).mark_add_inbox_task(stats_of)
        await uow.get(BigPlanStatsRepository).mark_inbox_task_done(stats_of)
    assert await _counts(world, stats_of) == (2, 1)

    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).mark_inbox_task_undone(stats_of)
    assert await _counts(world, stats_of) == (2, 0)

    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).mark_inbox_task_done(stats_of)
        await uow.get(BigPlanStatsRepository).mark_remove_inbox_task(
            stats_of, is_completed=True
        )
    assert await _counts(world, stats_of) == (1, 0)

    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).mark_remove_inbox_task(
            stats_of, is_completed=False
        )
    assert await _counts(world, stats_of) == (0, 0)


async def stats_do_not_count_below_nothing_or_past_all(world: World) -> None:
    """Nothing to remove, undo, or do refuses."""
    big_plan = await a_big_plan(world)
    stats_of = big_plan.ref_id

    async with world.uow() as uow:
        repository = uow.get(BigPlanStatsRepository)
        with pytest.raises(RecordNotFoundError):
            await repository.mark_remove_inbox_task(stats_of, is_completed=False)
        with pytest.raises(RecordNotFoundError):
            await repository.mark_inbox_task_undone(stats_of)
        with pytest.raises(RecordNotFoundError):
            await repository.mark_inbox_task_done(stats_of)

    assert await _counts(world, stats_of) == (0, 0)


async def stats_of_an_unknown_big_plan_are_not_found(world: World) -> None:
    """Nothing is counted for it, and nothing can be."""
    unknown = EntityId("9999")

    async with world.uow() as uow:
        repository = uow.get(BigPlanStatsRepository)
        assert await repository.load_by_key_optional(unknown) is None
        with pytest.raises(RecordNotFoundError):
            await repository.mark_add_inbox_task(unknown)
        with pytest.raises(RecordNotFoundError):
            await repository.save(
                BigPlanStats.new_stats(make_domain_context(), big_plan_ref_id=unknown)
            )
        with pytest.raises(RecordNotFoundError):
            await repository.remove(unknown)


async def stats_are_made_once_per_big_plan(world: World) -> None:
    """With the big plan, so a second set is refused."""
    big_plan = await a_big_plan(world)

    async with world.uow() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.get(BigPlanStatsRepository).create(
                BigPlanStats.new_stats(
                    make_domain_context(), big_plan_ref_id=big_plan.ref_id
                )
            )


async def stats_are_saved_found_and_removed(world: World) -> None:
    """For one big plan or several."""
    first = await a_big_plan(world, "First")
    second = await a_big_plan(world, "Second")

    async with world.uow() as uow:
        repository = uow.get(BigPlanStatsRepository)
        await repository.save(
            BigPlanStats.new_stats_for_big_plan(
                make_domain_context(),
                big_plan_ref_id=first.ref_id,
                all_inbox_tasks_cnt=3,
                completed_inbox_tasks_cnt=1,
            )
        )
        one = await repository.find_all(first.ref_id)
        both = await repository.find_all([first.ref_id, second.ref_id])
        await repository.remove(second.ref_id)
        left = await repository.find_all([first.ref_id, second.ref_id])

    assert [(s.all_inbox_tasks_cnt, s.completed_inbox_tasks_cnt) for s in one] == [
        (3, 1)
    ]
    assert {s.big_plan.ref_id for s in both} == {first.ref_id, second.ref_id}
    assert [s.big_plan.ref_id for s in left] == [first.ref_id]


async def a_big_plan_has_one_milestone_a_day(world: World) -> None:
    """Even when the first is archived."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01")
    async with world.uow() as uow:
        await uow.get_for(BigPlanMilestone).save(
            milestone.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        with pytest.raises(BigPlanMilestoneAlreadyExistsForDateError):
            await uow.get_for(BigPlanMilestone).create(
                BigPlanMilestone.new_big_plan_milestone(
                    world.domain_context(),
                    big_plan_ref_id=big_plan.ref_id,
                    date=ADate.from_str("2026-07-01"),
                    name=EntityName("Again"),
                )
            )
