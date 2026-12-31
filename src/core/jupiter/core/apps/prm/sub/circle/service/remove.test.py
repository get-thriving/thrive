"""Tests for the service that removes the links of a circle."""

from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.circle.service.remove import CircleRemoveService
from jupiter.core.apps.prm.testing.builders import a_circle, a_person, circles_of
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _remove_links(world: World, circle: Circle) -> None:
    async with world.uow() as uow:
        await CircleRemoveService().remove_links(
            world.domain_context(), uow, NoOpProgressReporter(), circle
        )


async def test_the_persons_leave_the_circle_and_only_it(world: World) -> None:
    """They stay in their other circles."""
    friends = await a_circle(world)
    family = await a_circle(world, "Family")
    grace = await a_person(world, circles=[friends, family])
    alan = await a_person(world, "Alan Turing", circles=[friends])

    await _remove_links(world, friends)

    assert await circles_of(world, grace) == {family.ref_id}
    assert await circles_of(world, alan) == set()
