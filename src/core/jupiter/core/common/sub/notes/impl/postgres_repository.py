"""Postgres implementation of the notes repository."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.root import (
    Note,
    NoteRepository,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.archived_filter import archived_filter
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from sqlalchemy import or_, select


class PostgresNoteRepository(PostgresLeafEntityRepository[Note], NoteRepository):
    """A repository of notes."""

    async def load_for_owner(
        self,
        owner: EntityLink,
        allow_archived: (
            bool | JupiterArchivalReason | list[JupiterArchivalReason]
        ) = False,
    ) -> Note:
        """Retrieve a note via its owner link."""
        encoded = self._realm_codec_registry.db_encode(owner)
        query_stmt = select(self._table).where(self._table.c.owner == encoded)
        query_stmt = query_stmt.where(archived_filter(self._table, allow_archived))
        result = (await self._connection.execute(query_stmt)).first()
        if result is None:
            raise EntityNotFoundError(
                f"Note with owner {encoded!s} does not exist",
            )
        return self._row_to_entity(result)

    async def load_optional_for_owner(
        self,
        owner: EntityLink,
        allow_archived: (
            bool | JupiterArchivalReason | list[JupiterArchivalReason]
        ) = False,
    ) -> Note | None:
        """Retrieve a note via its owner link."""
        encoded = self._realm_codec_registry.db_encode(owner)
        query_stmt = select(self._table).where(self._table.c.owner == encoded)
        query_stmt = query_stmt.where(archived_filter(self._table, allow_archived))
        result = (await self._connection.execute(query_stmt)).first()
        if result is None:
            return None
        return self._row_to_entity(result)

    async def find_all_for_note_collection(
        self,
        *,
        note_collection_ref_id: EntityId,
        allow_archived: (
            bool | JupiterArchivalReason | list[JupiterArchivalReason]
        ) = False,
        filter_ref_ids: list[EntityId] | None = None,
        filter_owner_types: list[str] | None = None,
        filter_owners: list[EntityLink] | None = None,
    ) -> list[Note]:
        """Find notes in a collection."""
        query_stmt = select(self._table).where(
            self._table.c.note_collection_ref_id == note_collection_ref_id.as_int(),
        )
        query_stmt = query_stmt.where(archived_filter(self._table, allow_archived))
        if filter_ref_ids:
            query_stmt = query_stmt.where(
                self._table.c.ref_id.in_([r.as_int() for r in filter_ref_ids]),
            )
        if filter_owner_types:
            query_stmt = query_stmt.where(
                or_(
                    *[
                        self._table.c.owner.like(f"{the_type}:%")
                        for the_type in filter_owner_types
                    ],
                ),
            )
        if filter_owners:
            encoded_owners = [
                self._realm_codec_registry.db_encode(link) for link in filter_owners
            ]
            query_stmt = query_stmt.where(self._table.c.owner.in_(encoded_owners))
        results = await self._connection.execute(query_stmt)
        return [self._row_to_entity(row) for row in results]
