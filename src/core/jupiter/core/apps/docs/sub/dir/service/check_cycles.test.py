"""Tests for finding a directory that would end up inside itself."""

import dataclasses

import pytest
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.service.check_cycles import (
    DirCheckCyclesService,
    DirTreeHasCyclesError,
)
from jupiter.core.apps.docs.testing.builders import a_dir, a_tree, the_root_dir
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _check(world: World, the_dir: Dir) -> None:
    async with world.uow() as uow:
        await DirCheckCyclesService().check_for_cycles(uow, the_dir)


def _moved(the_dir: Dir, parent_ref_id: EntityId) -> Dir:
    """The directory, as an update would leave it before it is saved."""
    return dataclasses.replace(the_dir, parent_dir_ref_id=parent_ref_id)


async def test_a_directory_moved_elsewhere_has_no_cycle(world: World) -> None:
    """Up to the root, or into a sibling."""
    recipes, cakes, *_ = await a_tree(world)
    root = await the_root_dir(world)
    notes = await a_dir(world, root.ref_id, "Notes")

    await _check(world, root)
    await _check(world, _moved(cakes, root.ref_id))
    await _check(world, _moved(recipes, notes.ref_id))


async def test_a_directory_cannot_go_into_itself_or_what_is_in_it(
    world: World,
) -> None:
    """However deep."""
    recipes, cakes, *_ = await a_tree(world)
    birthday = await a_dir(world, cakes.ref_id, "Birthday")

    for parent in (recipes, cakes, birthday):
        with pytest.raises(DirTreeHasCyclesError):
            await _check(world, _moved(recipes, parent.ref_id))
