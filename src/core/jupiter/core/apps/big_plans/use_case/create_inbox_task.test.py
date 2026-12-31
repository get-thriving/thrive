"""Tests for adding an inbox task to a big plan."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    big_plan_link,
)
from jupiter.core.apps.big_plans.use_case.create_inbox_task import (
    BigPlanCreateInboxTaskArgs,
    BigPlanCreateInboxTaskResult,
    BigPlanCreateInboxTaskUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_MUST_FINISH: dict[str, Any] = {
    "time_plan_activity_kind": TimePlanActivityKind.FINISH,
    "time_plan_activity_feasability": TimePlanActivityFeasability.MUST_DO,
}


async def _add_task(
    world: World,
    big_plan_ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> BigPlanCreateInboxTaskResult:
    fields: dict[str, Any] = {
        "big_plan_ref_id": big_plan_ref_id,
        "name": InboxTaskName("Pack boxes"),
        "time_plan_ref_id": None,
        "time_plan_activity_kind": None,
        "time_plan_activity_feasability": None,
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_date": None,
        "due_date": None,
    }
    fields.update(overrides)
    return await world.execute(
        BigPlanCreateInboxTaskUseCase,
        BigPlanCreateInboxTaskArgs(**fields),
        as_user=as_user,
    )


async def _workspace_of_collection(world: World, ref_id: EntityId) -> EntityId:
    async with world.uow() as uow:
        collection = await uow.get_for(InboxTaskCollection).load_by_id(ref_id)
    return collection.workspace.ref_id


async def test_a_task_is_added_and_counted(world: World) -> None:
    """Owned by the big plan, not started, in the big plan's stats."""
    big_plan = await a_big_plan(world, due_date=ADate.from_str("2026-07-31"))

    result = await _add_task(world, big_plan.ref_id)

    task = result.new_inbox_task
    assert task.owner == big_plan_link(big_plan)
    assert task.status == InboxTaskStatus.NOT_STARTED
    assert task.name == InboxTaskName("Pack boxes")
    assert result.new_time_plan_activity is None
    assert result.new_big_plan_time_plan_activity is None
    assert result.updated_big_plan_stats is not None
    assert result.updated_big_plan_stats.all_inbox_tasks_cnt == 1
    assert (
        await _workspace_of_collection(world, task.inbox_task_collection.ref_id)
        == world.workspace_ref_id
    )


async def test_a_task_in_a_time_plan_brings_its_big_plan_along(world: World) -> None:
    """Both are activities of the time plan, the big plan once."""
    big_plan = await a_big_plan(world)
    time_plan_ref_id = await a_weekly_time_plan(world)

    first = await _add_task(
        world, big_plan.ref_id, time_plan_ref_id=time_plan_ref_id, **_MUST_FINISH
    )
    second = await _add_task(
        world, big_plan.ref_id, time_plan_ref_id=time_plan_ref_id, **_MUST_FINISH
    )

    assert first.new_time_plan_activity is not None
    assert first.new_big_plan_time_plan_activity is not None
    assert first.new_big_plan_time_plan_activity.target == big_plan_link(big_plan)
    assert second.new_time_plan_activity is not None
    assert second.new_big_plan_time_plan_activity is None
    assert second.updated_big_plan_stats is not None
    assert second.updated_big_plan_stats.all_inbox_tasks_cnt == 2


@pytest.mark.parametrize(
    ("kind", "feasability", "message"),
    [
        (None, TimePlanActivityFeasability.MUST_DO, "activity kind"),
        (TimePlanActivityKind.FINISH, None, "activity feasability"),
    ],
)
async def test_a_time_plan_activity_needs_a_kind_and_feasability(
    world: World,
    kind: TimePlanActivityKind | None,
    feasability: TimePlanActivityFeasability | None,
    message: str,
) -> None:
    """Both of them."""
    big_plan = await a_big_plan(world)
    time_plan_ref_id = await a_weekly_time_plan(world)

    with pytest.raises(InputValidationError, match=message):
        await _add_task(
            world,
            big_plan.ref_id,
            time_plan_ref_id=time_plan_ref_id,
            time_plan_activity_kind=kind,
            time_plan_activity_feasability=feasability,
        )


async def test_a_writer_files_the_task_with_the_owner(world: World) -> None:
    """In the workspace of the big plan's owner."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)

    result = await _add_task(world, big_plan.ref_id, as_user=bob)

    assert (
        await _workspace_of_collection(
            world, result.new_inbox_task.inbox_task_collection.ref_id
        )
        == world.workspace_ref_id
    )


async def test_a_reader_cannot_add_a_task(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _add_task(world, big_plan.ref_id, as_user=bob)
