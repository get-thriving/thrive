"""A search index repository for free form searching across all entities in jupiter."""

import abc
from collections.abc import Iterable

from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.offset import SearchOffset
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import AboveGroundEntity
from jupiter.framework.storage.repository import Repository
from jupiter.framework.value import CompositeValue, value


@value
class SearchMatch(CompositeValue):
    """Information about a particular entity that was found."""

    summary: EntitySummary
    search_rank: float  # lower is better
    name_snippet: str
    note_snippet: str


@value
class SearchMatchesPage(CompositeValue):
    """One page of search hits plus the total number of matching entities."""

    matches: list[SearchMatch]
    total_match_count: int


class SearchRepository(Repository, abc.ABC):
    """A search index repository for free form searching across all entities."""

    @abc.abstractmethod
    async def upsert(
        self,
        workspace_ref_id: EntityId,
        search_domain_ref_id: EntityId,
        entity: AboveGroundEntity,
        note: Note | None,
        tag_ref_ids: Iterable[EntityId],
        contact_ref_ids: Iterable[EntityId],
        locations: list[Location],
        contacts: list[Contact],
        visible_to: Iterable[EntityId],
    ) -> str:
        """Add an entity and make it available for searching.

        When ``entity`` is a note row, pass the same ``Note`` instance so indexed
        body text stays in sync; otherwise pass ``None``.

        ``locations`` are the linked locations whose name, address, country, and GPS
        are denormalized into the search document; pass an empty list when there
        are no locations.

        ``contacts`` are the linked contacts; a person is indexed under the name of
        its contact, since the person itself only has a placeholder name. Pass an
        empty list when there are no contacts.

        Returns a provider-specific object id (Algolia object id, or a composite id
        for the SQLite implementation).
        """

    @abc.abstractmethod
    async def update_visible_to(
        self,
        workspace_ref_id: EntityId,
        search_domain_ref_id: EntityId,
        entity_type: str,
        entity_ref_id: EntityId,
        object_id: str,
        visible_to: Iterable[EntityId],
    ) -> None:
        """Update only which users can see an already-indexed entity.

        ``visible_to`` is the full ACL-derived reader set for the entity.
        Implementations should replace the stored visibility projection without
        re-indexing name, note, tags, location, or other document fields.
        """

    @abc.abstractmethod
    async def remove(
        self,
        workspace_ref_id: EntityId,
        search_domain_ref_id: EntityId,
        entity: AboveGroundEntity,
    ) -> None:
        """Remove an entity from the search index."""

    @abc.abstractmethod
    async def remove_by_object_id(
        self,
        workspace_ref_id: EntityId,
        search_domain_ref_id: EntityId,
        entity_type: str,
        entity_ref_id: EntityId,
        object_id: str,
    ) -> None:
        """Remove a row from the index when the crown entity is no longer addressable."""

    @abc.abstractmethod
    async def drop(self, workspace_ref_id: EntityId) -> None:
        """Remove all entries from the search index for a particular workspace."""

    @abc.abstractmethod
    async def search(
        self,
        user_ref_id: EntityId,
        workspace_ref_id: EntityId,
        query: SearchQuery,
        limit: SearchLimit,
        offset: SearchOffset,
        include_archived: bool,
        filter_entity_tags: Iterable[NamedEntityTag] | None,
        filter_tag_ref_ids: Iterable[EntityId] | None,
        filter_contact_ref_ids: Iterable[EntityId] | None,
        filter_location_ref_ids: Iterable[EntityId] | None,
        filter_created_time_after: ADate | None,
        filter_created_time_before: ADate | None,
        filter_last_modified_time_after: ADate | None,
        filter_last_modified_time_before: ADate | None,
        filter_archived_time_after: ADate | None,
        filter_archived_time_before: ADate | None,
    ) -> SearchMatchesPage:
        """Search for entities."""
