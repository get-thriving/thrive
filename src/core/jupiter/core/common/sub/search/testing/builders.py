"""Builders for the tests of search, in a `World`."""

import dataclasses
from collections.abc import Iterable
from typing import TypeVar

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import create_note, paragraph
from jupiter.core.common.sub.search.domain import SearchDomain
from jupiter.core.common.sub.search.entity_indexing_record import (
    SearchEntityIndexingRecord,
)
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.mutation_log_record import SearchMutationLogRecord
from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus
from jupiter.core.common.sub.search.offset import SearchOffset
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.common.sub.search.repository import SearchMatchesPage
from jupiter.core.common.sub.search.service.entity_index import SearchEntityIndexService
from jupiter.core.common.sub.search.service.mutation_indexing import (
    SearchIndexingForMutationService,
)
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.testing.builders import create_tag
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World, concept_registry, realm_codec_registry
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import AboveGroundEntity, ParentLink
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_EntityT = TypeVar("_EntityT", bound=AboveGroundEntity)


async def search_domain_ref_id(world: World) -> EntityId:
    """The id of the search domain of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(SearchDomain).load_by_parent(world.workspace_ref_id)
    return domain.ref_id


def a_list(
    name: str = "Books",
    ref_id: str = "5",
    *,
    at: Timestamp = DEFAULT_TEST_TIME,
) -> SmartList:
    """A smart list as it would be stored, made at a time, but not stored."""
    smart_list = SmartList.new_smart_list(
        make_domain_context(at), EntityId("1"), SmartListName(name), None
    )
    return smart_list.assign_ref_id(EntityId(ref_id))


def archived(entity: _EntityT, at: Timestamp = DEFAULT_TEST_TIME) -> _EntityT:
    """The entity, archived by its user at a time."""
    return entity.mark_archived(make_domain_context(at), JupiterArchivalReason.USER)


def a_note_on(entity: AboveGroundEntity, text: str) -> Note:
    """A note on an entity, not stored."""
    return Note.new_note(
        make_domain_context(),
        EntityId("1"),
        EntityLink.std(NamedEntityTag.from_entity(entity).value, entity.ref_id),
        [paragraph(text)],
    )


async def index(
    world: World,
    entity: AboveGroundEntity,
    *,
    note: Note | None = None,
    tag_ref_ids: Iterable[EntityId] = (),
    contact_ref_ids: Iterable[EntityId] = (),
    locations: list[Location] | None = None,
    contacts: list[Contact] | None = None,
    visible_to: Iterable[EntityId] | None = None,
) -> str:
    """Put an entity in the search index of the world's workspace.

    It is seen by the world's user, unless told who sees it.
    """
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        return await uow.search_repository.upsert(
            world.workspace_ref_id,
            domain_ref_id,
            entity,
            note,
            tag_ref_ids,
            contact_ref_ids,
            locations or [],
            contacts or [],
            [world.user_ref_id] if visible_to is None else visible_to,
        )


async def search_for(
    world: World,
    query: str,
    *,
    user_ref_id: EntityId | None = None,
    workspace_ref_id: EntityId | None = None,
    limit: int = 10,
    offset: int = 0,
    include_archived: bool = False,
    entity_tags: Iterable[NamedEntityTag] | None = None,
    tag_ref_ids: Iterable[EntityId] | None = None,
    contact_ref_ids: Iterable[EntityId] | None = None,
    location_ref_ids: Iterable[EntityId] | None = None,
    created_after: ADate | None = None,
    created_before: ADate | None = None,
    modified_after: ADate | None = None,
    modified_before: ADate | None = None,
    archived_after: ADate | None = None,
    archived_before: ADate | None = None,
) -> SearchMatchesPage:
    """Search the index of the world's workspace, as the world's user unless told."""
    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        return await uow.search_repository.search(
            user_ref_id or world.user_ref_id,
            workspace_ref_id or world.workspace_ref_id,
            SearchQuery(query),
            SearchLimit(limit),
            SearchOffset(offset),
            include_archived,
            entity_tags,
            tag_ref_ids,
            contact_ref_ids,
            location_ref_ids,
            created_after,
            created_before,
            modified_after,
            modified_before,
            archived_after,
            archived_before,
        )


def names_in(page: SearchMatchesPage) -> list[str]:
    """The names of what a search found, in the order found."""
    return [str(match.summary.name) for match in page.matches]


def an_indexing_record(
    domain_ref_id: EntityId,
    entity_ref_id: str = "5",
    entity_type: str = "SmartList",
    *,
    object_id: str = "SmartList:5",
    version: int = 6,
    at: Timestamp = DEFAULT_TEST_TIME,
) -> SearchEntityIndexingRecord:
    """The record of where an entity is in the index."""
    return SearchEntityIndexingRecord(
        created_time=at,
        last_modified_time=at,
        search_domain=ParentLink(domain_ref_id),
        entity_type=entity_type,
        entity_ref_id=EntityId(entity_ref_id),
        object_id=object_id,
        index_method_version=version,
    )


def a_queued_mutation(
    domain_ref_id: EntityId, *, at: Timestamp = DEFAULT_TEST_TIME
) -> SearchMutationLogRecord:
    """A mutation waiting to be indexed, queued at a time."""
    return SearchMutationLogRecord.new_unindexed(
        make_domain_context(at), domain_ref_id, MutationId.new()
    )


def entity_index_service(world: World) -> SearchEntityIndexService:
    """The service that indexes one entity, on the world's storage and clock."""
    return SearchEntityIndexService(world.ports, concept_registry(), world.time)


@dataclasses.dataclass(frozen=True)
class LinkedChore:
    """A stored chore, with a note, a tag, a contact and a location."""

    chore: Chore
    tag_ref_id: EntityId
    contact_ref_id: EntityId
    location_ref_id: EntityId

    @property
    def link(self) -> EntityLink:
        """The link to the chore."""
        return EntityLink.std(NamedEntityTag.CHORE.value, self.chore.ref_id)


async def a_chore_named(world: World, name: str = "Books") -> Chore:
    """A stored chore, not indexed."""
    created = await world.execute(
        ChoreCreateUseCase, chore_create_args(name=ChoreName(name))
    )
    return created.new_chore


async def link_everything_to(
    world: World, link: EntityLink
) -> tuple[EntityId, EntityId, EntityId]:
    """Put a note "Herbert", a tag, a contact "Frank" and Big Ben on an entity.

    Returns the ids of the tag, the contact and the location.
    """
    await create_note(world, link, [paragraph("Herbert")])
    tag = await create_tag(world, "fiction")
    await world.execute(
        TagLinkUpsertUseCase, TagLinkUpsertArgs(owner=link, tag_names={tag.name})
    )
    contact_link = await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=link, contact_names={ContactName("Frank")}),
    )
    location = await create_location(world, "Big Ben")
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=link, locations_ref_ids=[location.ref_id]),
    )
    (contact_ref_id,) = contact_link.contact_link.contacts_ref_ids
    return tag.ref_id, contact_ref_id, location.ref_id


async def a_linked_chore(world: World, name: str = "Books") -> LinkedChore:
    """A chore with a note "Herbert", a tag, a contact "Frank" and Big Ben."""
    chore = await a_chore_named(world, name)
    tag_ref_id, contact_ref_id, location_ref_id = await link_everything_to(
        world, EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
    )
    return LinkedChore(chore, tag_ref_id, contact_ref_id, location_ref_id)


def mutation_indexing_service(world: World) -> SearchIndexingForMutationService:
    """The service that indexes what one mutation did, on the world's storage."""
    return SearchIndexingForMutationService(
        world.ports,
        concept_registry(),
        realm_codec_registry(),
        world.time,
        world.invocation_recorder,
    )


async def queued_mutation_ids(world: World) -> list[MutationId]:
    """The mutations of the world's workspace waiting to be indexed, oldest first."""
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        records = await uow.search_mutation_log_record_repository.find_all(
            domain_ref_id
        )
    return [
        record.mutation_id
        for record in sorted(records, key=lambda record: record.created_time)
        if record.status == SearchMutationLogStatus.UNINDEXED
    ]


async def clear_queue(world: World) -> None:
    """Forget the mutations of the world's workspace waiting to be indexed."""
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        await uow.search_mutation_log_record_repository.remove_all_for_search_domain(
            domain_ref_id
        )


async def index_what_was_queued(world: World) -> None:
    """Index what the queued mutations did, as the drain does, and forget them."""
    service = mutation_indexing_service(world)
    for mutation_id in await queued_mutation_ids(world):
        await service.apply_for_mutation(mutation_id)
    await clear_queue(world)
