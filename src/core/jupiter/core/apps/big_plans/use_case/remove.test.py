"""Tests for removing a big plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
    what_else_hangs_off,
)
from jupiter.core.apps.big_plans.use_case.remove import (
    BigPlanRemoveArgs,
    BigPlanRemoveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_big_plan_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing it had is left."""
    big_plan, _ = await a_dressed_up_big_plan(world)
    await a_big_plan_task(world, big_plan)

    await world.execute(BigPlanRemoveUseCase, BigPlanRemoveArgs(ref_id=big_plan.ref_id))

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(BigPlan).load_by_id(big_plan.ref_id, allow_archived=True)
    left = await what_hangs_off(world, big_plan_link(big_plan))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, big_plan)
    assert all(found == [] for found in left_else.values()), left_else


async def test_a_writer_can_remove_a_shared_big_plan(world: World) -> None:
    """From the owner's workspace; a reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)
    await invite(world, big_plan_link(big_plan), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanRemoveUseCase,
            BigPlanRemoveArgs(ref_id=big_plan.ref_id),
            as_user=carol,
        )
    await world.execute(
        BigPlanRemoveUseCase, BigPlanRemoveArgs(ref_id=big_plan.ref_id), as_user=bob
    )

    assert (await what_hangs_off(world, big_plan_link(big_plan)))["inbox_tasks"] == []
