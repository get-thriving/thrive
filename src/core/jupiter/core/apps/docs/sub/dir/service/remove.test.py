"""Tests for removing a directory with all that is in it."""

import pytest
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.service.remove import DirRemoveService
from jupiter.core.apps.docs.testing.builders import (
    a_tree,
    dir_link,
    doc_link,
    load_dir,
    load_doc,
    note_of,
    the_root_dir,
)
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _remove(world: World, the_dir: Dir) -> None:
    async with world.uow() as uow:
        await DirRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), the_dir
        )


async def test_a_directory_is_removed_with_all_in_it(world: World) -> None:
    """Its directories and docs, with their notes, links and publishing."""
    recipes, cakes, pancakes, sponge = await a_tree(world)
    await dress_up(
        world,
        dir_link(recipes),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )
    await dress_up(world, doc_link(sponge), contact=False, note=False, publish=True)

    await _remove(world, recipes)

    for the_dir in (recipes, cakes):
        assert await load_dir(world, the_dir) is None
    for doc in (pancakes, sponge):
        assert await load_doc(world, doc) is None
        assert await note_of(world, doc) is None
    for link in (dir_link(recipes), doc_link(sponge)):
        left = await what_hangs_off(world, link)
        assert all(found == [] for found in left.values()), left
    assert await load_dir(world, await the_root_dir(world)) is not None


async def test_the_root_directory_is_never_removed(world: World) -> None:
    """Everything is in it."""
    with pytest.raises(Exception, match="root directory"):
        await _remove(world, await the_root_dir(world))
