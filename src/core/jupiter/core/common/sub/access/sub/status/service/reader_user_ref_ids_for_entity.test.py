"""Tests for finding who can read an entity."""

from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_milestone,
    big_plan_link,
    milestone_link,
)
from jupiter.core.apps.working_mem.testing.builders import the_working_mem
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.service.reader_user_ref_ids_for_entity import (
    ReaderUserRefIdsForEntityService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink


async def test_everyone_with_access_can_read(world: World) -> None:
    """The owner and every user it is shared with, at any level."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    await another_user(world, "Dan", "dan@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.READER)
    await invite(world, todo, cat, level=AccessLevel.COMMENTER)

    async with world.uow() as uow:
        readers = await ReaderUserRefIdsForEntityService().do_it(uow, todo)

    assert set(readers) == {world.user_ref_id, bob, cat}


async def test_a_milestone_is_read_by_whoever_reads_its_big_plan(
    world: World,
) -> None:
    """It has no access rows of its own."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await invite(world, big_plan_link(big_plan), bob)

    async with world.uow() as uow:
        readers = await ReaderUserRefIdsForEntityService().do_it(
            uow, milestone_link(milestone)
        )

    assert set(readers) == {world.user_ref_id, bob}


async def test_working_memory_is_read_by_the_user_of_its_workspace(
    world: World,
) -> None:
    """And by no one else."""
    await another_user(world)
    working_mem = await the_working_mem(world)

    async with world.uow() as uow:
        readers = await ReaderUserRefIdsForEntityService().do_it(
            uow, EntityLink.std(NamedEntityTag.WORKING_MEM.value, working_mem.ref_id)
        )

    assert readers == [world.user_ref_id]
