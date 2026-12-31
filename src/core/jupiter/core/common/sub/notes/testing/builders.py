"""Builders for notes, in a `World` or with no storage."""

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.content_block import (
    CorrelationId,
    OneOfNoteContentBlock,
    ParagraphBlock,
)
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.notes.use_case.create import (
    NoteCreateArgs,
    NoteCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def paragraph(text: str, correlation_id: str = "p1") -> ParagraphBlock:
    """A paragraph of text."""
    return ParagraphBlock(
        kind="paragraph", correlation_id=CorrelationId(correlation_id), text=text
    )


async def a_chore(world: World, *, as_user: EntityId | None = None) -> EntityLink:
    """The link to a new chore, which a note can be about."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id)


async def create_note(
    world: World,
    owner: EntityLink,
    content: list[OneOfNoteContentBlock] | None = None,
    *,
    as_user: EntityId | None = None,
) -> Note:
    """A note on an entity, made the way the WebUI makes one."""
    result = await world.execute(
        NoteCreateUseCase,
        NoteCreateArgs(owner=owner, content=content or [paragraph("Hello")]),
        as_user=as_user,
    )
    return result.new_note


async def note_collection_ref_id(world: World) -> EntityId:
    """The id of the notes of the world's workspace."""
    async with world.uow() as uow:
        collection = await uow.get_for(NoteCollection).load_by_parent(
            world.workspace_ref_id
        )
    return collection.ref_id


async def working_mem_note_of(world: World) -> Note:
    """The note of the working memory signing up made, which is its body."""
    collection_ref_id = await note_collection_ref_id(world)
    async with world.uow() as uow:
        notes = await uow.get(NoteRepository).find_all_for_note_collection(
            note_collection_ref_id=collection_ref_id,
            filter_owner_types=[NamedEntityTag.WORKING_MEM.value],
        )
    return notes[0]
