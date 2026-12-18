"""Tests for creating a chore."""

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import (
    ChoreCreateUseCase,
)
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import AspectRepository
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.use_case import UnavailableForContextError


async def test_stores_the_chore_under_the_root_aspect(world: World) -> None:
    """Without an aspect, a chore goes under the root one of the life plan."""
    result = await world.execute(ChoreCreateUseCase, chore_create_args(is_key=True))

    async with world.uow() as uow:
        chore = await uow.get_for(Chore).load_by_id(result.new_chore.ref_id)
        life_plan = await uow.get_for(LifePlan).load_by_parent(world.workspace_ref_id)
        root_aspect = await uow.get(AspectRepository).load_root_aspect(life_plan.ref_id)
    assert chore.name == ChoreName("Water the plants")
    assert chore.gen_params.period == RecurringTaskPeriod.WEEKLY
    assert chore.is_key
    assert not chore.suspended
    assert chore.aspect_ref_id == root_aspect.ref_id
    assert result.new_time_plan_activity is None


async def test_generates_the_inbox_task_for_this_period(world: World) -> None:
    """A new chore gets its task for the current week straight away."""
    result = await world.execute(ChoreCreateUseCase, chore_create_args())

    async with world.uow() as uow:
        inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None,
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id),
        )
    assert len(inbox_tasks) == 1
    assert str(inbox_tasks[0].name).startswith("Water the plants")


async def test_an_aspect_needs_the_life_plan_feature(world: World) -> None:
    """Without the life plan, a chore cannot be put under an aspect."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            ChoreCreateUseCase, chore_create_args(aspect_ref_id=EntityId("1"))
        )
