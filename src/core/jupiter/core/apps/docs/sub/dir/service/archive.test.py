"""Tests for archiving a directory with all that is in it."""

import pytest
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.service.archive import DirArchiveService
from jupiter.core.apps.docs.testing.builders import (
    a_tree,
    dir_link,
    doc_link,
    load_dir,
    load_doc,
    note_of,
    the_root_dir,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, the_dir: Dir) -> None:
    async with world.uow() as uow:
        await DirArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            the_dir,
            JupiterArchivalReason.USER,
        )


async def test_a_directory_is_archived_with_all_in_it(world: World) -> None:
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

    await _archive(world, recipes)

    for the_dir in (recipes, cakes):
        stored = await load_dir(world, the_dir)
        assert stored is not None
        assert stored.archived
    for doc in (pancakes, sponge):
        stored_doc = await load_doc(world, doc)
        assert stored_doc is not None
        assert stored_doc.archived
        note = await note_of(world, doc)
        assert note is not None
        assert note.archived
    assert await what_hangs_off(world, dir_link(recipes)) == {
        "inbox_tasks": [],
        "notes": [],
        "tag_links": [True],
        "contact_links": [],
        "location_links": [],
        "publish_entities": [True],
    }
    assert await what_hangs_off(world, doc_link(sponge)) == {
        "inbox_tasks": [],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [],
        "location_links": [True],
        "publish_entities": [True],
    }


async def test_archiving_it_again_does_nothing(world: World) -> None:
    """It is archived already."""
    recipes, *_ = await a_tree(world)
    await _archive(world, recipes)
    archived = await load_dir(world, recipes)
    assert archived is not None

    await _archive(world, archived)

    again = await load_dir(world, recipes)
    assert again == archived


async def test_the_root_directory_is_never_archived(world: World) -> None:
    """Everything is in it."""
    with pytest.raises(Exception, match="root directory"):
        await _archive(world, await the_root_dir(world))
