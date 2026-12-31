"""Tests for finding the scheduling params that apply to a time plan activity."""

from typing import Any

from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import a_chore, a_chore_stack
from jupiter.core.apps.habits.testing.builders import a_habit, a_habit_stack
from jupiter.core.apps.time_plans.service.scheduling_params_loader import (
    SchedulingParamsLoader,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.scheduling_params import Schedulability, SchedulingParams
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_todo_task
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

_KIND = TimePlanActivityKind.FINISH
_MUST_DO = TimePlanActivityFeasability.MUST_DO
_NOT_SCHEDULABLE = Schedulability.NOT_SCHEDULABLE


def _twice_for(mins: int) -> dict[str, Any]:
    return {
        "schedulability": Schedulability.SCHEDULABLE,
        "scheduling_event_duration_mins": mins,
        "scheduling_event_count": 2,
    }


async def test_each_kind_of_owner_gives_its_own_params(world: World) -> None:
    """A todo task, a habit, a chore and a big plan, each by its tag and id."""
    todo = (await a_todo(world, **_twice_for(15))).new_todo_task
    habit = await a_habit(world, **_twice_for(20))
    chore = await a_chore(world, **_twice_for(25))
    big_plan = await a_big_plan(world, **_twice_for(30))

    async with world.uow() as uow:
        by_owner = await SchedulingParamsLoader.load_for_owners(
            uow,
            [
                EntityLink.std(NamedEntityTag.TODO_TASK.value, todo.ref_id),
                EntityLink.std(NamedEntityTag.HABIT.value, habit.ref_id),
                EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
                EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id),
            ],
        )

    assert {key: params.event_duration_mins for key, params in by_owner.items()} == {
        (NamedEntityTag.TODO_TASK.value, todo.ref_id): 15,
        (NamedEntityTag.HABIT.value, habit.ref_id): 20,
        (NamedEntityTag.CHORE.value, chore.ref_id): 25,
        (NamedEntityTag.BIG_PLAN.value, big_plan.ref_id): 30,
    }
    assert all(params.event_count == 2 for params in by_owner.values())


async def test_owners_with_no_params_or_not_found_are_left_out(world: World) -> None:
    """Another kind of owner, a link of another purpose, or one that is gone."""
    habit = await a_habit(world)

    async with world.uow() as uow:
        by_owner = await SchedulingParamsLoader.load_for_owners(
            uow,
            [
                EntityLink.std(NamedEntityTag.METRIC.value, EntityId("1")),
                EntityLink(
                    the_type=NamedEntityTag.HABIT.value,
                    ref_id=habit.ref_id,
                    purpose="other",
                ),
                EntityLink.std(NamedEntityTag.CHORE.value, EntityId("999")),
            ],
        )
        nothing = await SchedulingParamsLoader.load_for_owners(uow, [])

    assert by_owner == {}
    assert nothing == {}


async def test_an_inbox_task_takes_after_what_made_it(world: World) -> None:
    """The params of its owner, or the defaults when the owner is gone."""
    todo = await a_todo(world, schedulability=_NOT_SCHEDULABLE)
    orphan = await store_todo_task(
        world, EntityId("999"), at=world.time.get_current_time()
    )

    async with world.uow() as uow:
        of_todo = await SchedulingParamsLoader.load_for_activity(
            uow,
            TimePlanActivity.new_activity_for_inbox_task(
                world.domain_context(),
                time_plan_ref_id=EntityId("1"),
                inbox_task_ref_id=todo.new_inbox_task.ref_id,
                kind=_KIND,
                feasability=_MUST_DO,
            ),
        )
        of_orphan = await SchedulingParamsLoader.load_for_activity(
            uow,
            TimePlanActivity.new_activity_for_inbox_task(
                world.domain_context(),
                time_plan_ref_id=EntityId("1"),
                inbox_task_ref_id=orphan.ref_id,
                kind=_KIND,
                feasability=_MUST_DO,
            ),
        )

    assert of_todo == SchedulingParams.not_schedulable()
    assert of_orphan == SchedulingParams.default()


async def test_a_habit_activity_takes_the_habits_params(world: World) -> None:
    """Straight from the habit."""
    habit = await a_habit(world, difficulty=Difficulty.HARD)

    async with world.uow() as uow:
        params = await SchedulingParamsLoader.load_for_activity(
            uow,
            TimePlanActivity.new_activity_for_habit(
                world.domain_context(),
                time_plan_ref_id=EntityId("1"),
                habit_ref_id=habit.ref_id,
                kind=_KIND,
                feasability=_MUST_DO,
            ),
        )

    assert params == habit.scheduling_params
    assert params == SchedulingParams.default_for(Difficulty.HARD)


async def test_a_habit_stack_can_be_scheduled_if_one_of_its_habits_can(
    world: World,
) -> None:
    """Only when none of them can is the stack left out of the calendar."""
    no_sweets = await a_habit(world, "No sweets", schedulability=_NOT_SCHEDULABLE)
    no_phone = await a_habit(world, "No phone", schedulability=_NOT_SCHEDULABLE)
    reading = await a_habit(world, "Read a book")
    all_off = await a_habit_stack(world, "Abstain", no_sweets, no_phone)
    mixed = await a_habit_stack(world, "Evenings", reading)
    empty = await a_habit_stack(world, "Nothing yet")

    async def _params_of(ref_id: EntityId) -> SchedulingParams:
        async with world.uow() as uow:
            return await SchedulingParamsLoader.load_for_activity(
                uow,
                TimePlanActivity.new_activity_for_habit_stack(
                    world.domain_context(),
                    time_plan_ref_id=EntityId("1"),
                    habit_stack_ref_id=ref_id,
                    kind=_KIND,
                    feasability=_MUST_DO,
                ),
            )

    assert await _params_of(all_off.ref_id) == SchedulingParams.not_schedulable()
    assert await _params_of(mixed.ref_id) == SchedulingParams.default()
    assert await _params_of(empty.ref_id) == SchedulingParams.default()


async def test_a_chore_stack_follows_its_chores_too(world: World) -> None:
    """The same rule, for the chores of a stack."""
    dusting = await a_chore(world, "Dusting", schedulability=_NOT_SCHEDULABLE)
    hoovering = await a_chore(world, "Hoovering")
    all_off = await a_chore_stack(world, "Quiet chores", dusting)

    async def _params_of(ref_id: EntityId) -> SchedulingParams:
        async with world.uow() as uow:
            return await SchedulingParamsLoader.load_for_activity(
                uow,
                TimePlanActivity.new_activity_for_chore_stack(
                    world.domain_context(),
                    time_plan_ref_id=EntityId("1"),
                    chore_stack_ref_id=ref_id,
                    kind=_KIND,
                    feasability=_MUST_DO,
                ),
            )

    assert await _params_of(all_off.ref_id) == SchedulingParams.not_schedulable()
    mixed = await a_chore_stack(world, "Cleaning", hoovering)
    assert await _params_of(mixed.ref_id) == SchedulingParams.default()
