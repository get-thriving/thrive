"""Tests for the service that removes a person."""

from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.service.remove import PersonRemoveService
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    an_occasion,
    blocks_of,
    circles_of,
    load_occasion,
    load_person,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _remove(world: World, person: Person) -> None:
    async with world.uow() as uow:
        prm = await uow.get_for(PRM).load_by_id(person.parent_ref_id)
        await PersonRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), prm, person
        )


async def test_a_person_is_removed_with_all_they_own(world: World) -> None:
    """Their contact link, catch ups, occasions and what hangs off those."""
    friends = await a_circle(world)
    grace = await a_person(
        world, catch_up_period=RecurringTaskPeriod.WEEKLY, circles=[friends]
    )
    birthday = await an_occasion(world, grace)
    await dress_up(world, person_link(grace), contact=False, publish=True)
    await regen(world, grace)
    assert await tasks_of(world, person_link(grace)) != []
    assert await circles_of(world, grace) == {friends.ref_id}

    await _remove(world, grace)

    assert await load_person(world, grace) is None
    assert await load_occasion(world, birthday) is None
    assert await tasks_of(world, person_link(grace)) == []
    assert await tasks_of(world, occasion_link(birthday)) == []
    assert await blocks_of(world, birthday) == []
    assert await circles_of(world, grace) == set()
    left = await what_hangs_off(world, person_link(grace))
    assert all(found == [] for found in left.values()), left


async def test_the_others_in_their_circles_stay(world: World) -> None:
    """With their circles."""
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])
    alan = await a_person(world, "Alan Turing", circles=[friends])

    await _remove(world, grace)

    assert await circles_of(world, alan) == {friends.ref_id}


async def test_the_occasion_with_the_persons_id_is_not_touched(world: World) -> None:
    """Even another user's, whose tasks once went with the person."""
    bob = await another_user(world)
    grace = await a_person(world)
    alans = [await a_person(world, "Alan Turing", as_user=bob)]
    occasions = [await an_occasion(world, alans[0], as_user=bob)]
    while occasions[-1].ref_id < grace.ref_id:
        occasions.append(
            await an_occasion(world, alans[0], f"Day {len(occasions)}", as_user=bob)
        )
    [same_id] = [o for o in occasions if o.ref_id == grace.ref_id]
    await regen(world, alans[0], as_user=bob)
    assert len(await tasks_of(world, occasion_link(same_id))) == 5

    await _remove(world, grace)

    assert len(await tasks_of(world, occasion_link(same_id))) == 5
