"""Tests for removing a doc."""

from jupiter.core.apps.docs.sub.doc.service.remove import DocRemoveService
from jupiter.core.apps.docs.testing.builders import (
    a_doc,
    doc_link,
    load_doc,
    the_root_dir,
)
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def test_a_doc_is_removed_with_all_it_owns(world: World) -> None:
    """Its note, tags, location and publishing."""
    doc = await a_doc(world, (await the_root_dir(world)).ref_id)
    await dress_up(world, doc_link(doc), contact=False, note=False, publish=True)

    async with world.uow() as uow:
        await DocRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), doc
        )

    assert await load_doc(world, doc) is None
    left = await what_hangs_off(world, doc_link(doc))
    assert all(found == [] for found in left.values()), left
