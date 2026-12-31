"""Tests for loading a big plan."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
)
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.big_plans.use_case.load import (
    BigPlanLoadArgs,
    BigPlanLoadUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_owner_loads_a_big_plan_with_what_hangs_off_it(world: World) -> None:
    """And their own access to it."""
    big_plan, milestone = await a_dressed_up_big_plan(world)
    task = await a_big_plan_task(world, big_plan)

    result = await world.execute(
        BigPlanLoadUseCase, BigPlanLoadArgs(ref_id=big_plan.ref_id, allow_archived=None)
    )

    assert result.big_plan == big_plan
    assert result.milestones == [milestone]
    assert [it.ref_id for it in result.inbox_tasks] == [task.ref_id]
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_big_plan_is_loaded_only_when_asked(world: World) -> None:
    """With its archived tasks."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    await world.execute(
        BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=big_plan.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            BigPlanLoadUseCase,
            BigPlanLoadArgs(ref_id=big_plan.ref_id, allow_archived=False),
        )
    result = await world.execute(
        BigPlanLoadUseCase, BigPlanLoadArgs(ref_id=big_plan.ref_id, allow_archived=True)
    )

    assert result.big_plan.archived
    assert [it.archived for it in result.inbox_tasks] == [True]


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    result = await world.execute(
        BigPlanLoadUseCase,
        BigPlanLoadArgs(ref_id=big_plan.ref_id, allow_archived=None),
        as_user=bob,
    )

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanLoadUseCase,
            BigPlanLoadArgs(ref_id=big_plan.ref_id, allow_archived=None),
            as_user=carol,
        )
