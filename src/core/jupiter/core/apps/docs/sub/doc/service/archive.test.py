"""Tests for archiving a doc."""

from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.apps.docs.sub.doc.service.archive import DocArchiveService
from jupiter.core.apps.docs.testing.builders import (
    a_doc,
    doc_link,
    load_doc,
    the_root_dir,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, doc: Doc) -> None:
    async with world.uow() as uow:
        await DocArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            doc,
            JupiterArchivalReason.USER,
        )


async def test_a_doc_is_archived_with_all_it_owns(world: World) -> None:
    """Its note, tags, location and publishing, and twice is the same as once."""
    doc = await a_doc(world, (await the_root_dir(world)).ref_id)
    await dress_up(world, doc_link(doc), contact=False, note=False, publish=True)

    await _archive(world, doc)
    await _archive(world, doc)

    stored = await load_doc(world, doc)
    assert stored is not None
    assert stored.archived
    assert (
        stored.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
    )
    assert await what_hangs_off(world, doc_link(doc)) == {
        "inbox_tasks": [],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [],
        "location_links": [True],
        "publish_entities": [True],
    }
