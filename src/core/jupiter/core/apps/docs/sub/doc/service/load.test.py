"""Tests for loading a doc with what hangs off it."""

import pytest
from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.apps.docs.sub.doc.service.load import DocLoadResult, DocLoadService
from jupiter.core.apps.docs.testing.builders import (
    a_doc,
    doc_link,
    the_root_dir,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.crown_entity_reader import (
    AclCrownEntityReader,
    UnrestrictedCrownEntityReader,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    doc: Doc,
    *,
    user_ref_id: EntityId | None = None,
    allow_archived: bool = False,
    include_publish_entity: bool = True,
) -> DocLoadResult:
    async with world.uow() as uow:
        return await DocLoadService().do_it(
            uow,
            doc,
            crown_entity_reader=(
                AclCrownEntityReader(uow, user_ref_id)
                if user_ref_id is not None
                else UnrestrictedCrownEntityReader(uow)
            ),
            user_ref_id=user_ref_id,
            allow_archived=allow_archived,
            include_publish_entity=include_publish_entity,
        )


async def test_a_doc_comes_with_what_hangs_off_it(world: World) -> None:
    """Its note, tags, location, publishing, owner and the access of who asks."""
    doc = await a_doc(world, (await the_root_dir(world)).ref_id)
    await dress_up(world, doc_link(doc), contact=False, note=False, publish=True)

    result = await _load(world, doc, user_ref_id=world.user_ref_id)

    assert result.doc.ref_id == doc.ref_id
    assert result.note.owner == doc_link(doc)
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.location is not None
    assert result.publish_entity is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_a_bare_doc_for_a_guest(world: World) -> None:
    """No tags, location, publishing or access."""
    doc = await a_doc(world, (await the_root_dir(world)).ref_id)

    result = await _load(world, doc, include_publish_entity=False)

    assert result.tags == []
    assert result.location is None
    assert result.publish_entity is None
    assert result.access_status is None


async def test_an_archived_doc_loads_only_when_asked(world: World) -> None:
    """With its archived note."""
    doc = await a_doc(world, (await the_root_dir(world)).ref_id)
    async with world.uow() as uow:
        await uow.get_for(Doc).save(
            doc.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await _load(world, doc)
    assert (await _load(world, doc, allow_archived=True)).doc.archived
