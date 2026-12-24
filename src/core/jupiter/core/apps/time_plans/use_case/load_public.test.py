"""Tests for loading a published time plan, as anyone."""

import pytest
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.archive import (
    TimePlanArchiveArgs,
    TimePlanArchiveUseCase,
)
from jupiter.core.apps.time_plans.use_case.load_public import (
    TimePlanLoadPublicArgs,
    TimePlanLoadPublicUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case_io import UseCaseResultBase


async def _load(world: World, external_id: PublishExternalId) -> UseCaseResultBase:
    return await world.execute(
        TimePlanLoadPublicUseCase,
        TimePlanLoadPublicArgs(external_id=external_id),
        as_user=AS_GUEST,
    )


async def test_a_published_time_plan_is_loaded_by_anyone(world: World) -> None:
    """With its targets, but not the plans around it, its publishing or access."""
    weekly = await a_time_plan(world)
    await a_time_plan(world, RecurringTaskPeriod.DAILY)
    todo = await a_todo(world)
    await plan_inbox_tasks(world, weekly, todo.new_inbox_task.ref_id)
    published = await publish_entity(world, time_plan_link(weekly), activate=True)

    result = await world.execute(
        TimePlanLoadPublicUseCase,
        TimePlanLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.time_plan.ref_id == weekly.ref_id
    assert result.note.owner == time_plan_link(weekly)
    assert [it.ref_id for it in result.target_inbox_tasks or []] == [
        todo.new_inbox_task.ref_id
    ]
    assert result.sub_period_time_plans is None
    assert result.completed_nontarget_inbox_tasks is None
    assert result.publish_entity is None
    assert result.access_status is None
    assert result.owner.ref_id == world.user_ref_id


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    plan = await a_time_plan(world)
    draft = await publish_entity(world, time_plan_link(plan))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a time plan."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a time plan"):
        await _load(world, published.external_id)


async def test_an_archived_time_plan_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    plan = await a_time_plan(world)
    published = await publish_entity(world, time_plan_link(plan), activate=True)
    await world.execute(TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=plan.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return time_plan_link(await a_time_plan(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
