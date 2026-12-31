"""Tests for the service that removes an occasion."""

from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.sub.occasion.service.remove import (
    OccasionRemoveService,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    blocks_of,
    load_occasion,
    occasion_link,
    regen,
    tasks_of,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.common.sub.inbox_tasks.testing.builders import plan_in_a_week
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _remove(world: World, occasion: Occasion) -> None:
    async with world.uow() as uow:
        await OccasionRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), occasion.ref_id
        )


async def test_an_occasion_is_removed_with_all_it_owns(world: World) -> None:
    """Its tasks, time blocks, note and tags; the other occasions stay."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    wedding = await an_occasion(world, grace, "Wedding", day=1, month=6)
    await dress_up(world, occasion_link(birthday), contact=False, location=False)
    await regen(world, grace)
    assert len(await tasks_of(world, occasion_link(birthday))) == 5
    assert len(await blocks_of(world, birthday)) == 5

    await _remove(world, birthday)

    assert await load_occasion(world, birthday) is None
    assert await tasks_of(world, occasion_link(birthday)) == []
    assert await blocks_of(world, birthday) == []
    left = await what_hangs_off(world, occasion_link(birthday))
    assert all(found == [] for found in left.values()), left
    assert await load_occasion(world, wedding) is not None
    assert len(await tasks_of(world, occasion_link(wedding))) == 5


async def test_the_plans_its_tasks_are_in_forget_them(world: World) -> None:
    """Nothing is left in a plan pointing at what is gone."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)
    [*_, task] = await tasks_of(world, occasion_link(birthday))
    time_plan_ref_id = await plan_in_a_week(world, task)

    await _remove(world, birthday)

    async with world.uow() as uow:
        left = await uow.get_for(TimePlanActivity).find_all(
            time_plan_ref_id, allow_archived=True
        )
    assert left == []
