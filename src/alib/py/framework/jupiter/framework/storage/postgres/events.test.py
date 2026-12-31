"""Tests for the events table of the Postgres storage."""

import dataclasses
from collections.abc import AsyncIterator

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.event import EventKind
from jupiter.framework.storage.postgres.events import (
    build_event_table,
    find_entity_events_by_mutation_id,
    find_entity_events_by_timestamp_desc,
    insert_removed_entity_event,
    remove_events,
    upsert_events,
)
from jupiter.framework.testing.sample.archival_reason import ArchivalReason
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_context import SAMPLE_EVENT_SOURCE, sample_ctx
from jupiter.framework.testing.sample_world import PostgresSampleWorld, sample_metadata
from jupiter.framework.update_action import UpdateAction
from sqlalchemy import Table, func, select
from sqlalchemy.ext.asyncio import AsyncConnection

_LATER = Timestamp.from_components(2026, 6, 16, 9, 0)


@pytest.fixture()
def event_table() -> Table:
    """The events table, as the sample domain's tables have it."""
    return sample_metadata("postgres").tables["mutation_entity_event"]


@pytest.fixture()
async def conn(
    postgres_sample_world: PostgresSampleWorld,
) -> AsyncIterator[AsyncConnection]:
    """A connection to the sample database, in a transaction."""
    async with postgres_sample_world.connection.sql_engine.begin() as connection:
        yield connection


def _renamed(book: Book) -> Book:
    return book.update(
        sample_ctx(_LATER),
        name=UpdateAction.change_to(BookName("Dune Messiah")),
        genre=UpdateAction.do_nothing(),
    )


async def _count(conn: AsyncConnection, event_table: Table) -> int:
    return (
        await conn.execute(select(func.count()).select_from(event_table))
    ).scalar_one()


def test_every_entity_shares_the_one_table(event_table: Table) -> None:
    """Building the table again gives back the one already in the metadata."""
    assert event_table.metadata is not None
    again = build_event_table(event_table, event_table.metadata)

    assert again is event_table
    assert [c.name for c in event_table.primary_key.columns] == [
        "entity_type",
        "entity_ref_id",
        "entity_version",
        "kind",
        "name",
        "trace_id",
        "mutation_id",
        "timestamp",
        "session_index",
    ]
    (unique,) = event_table.indexes
    assert unique.unique
    assert [c.name for c in unique.columns] == [
        "entity_type",
        "entity_ref_id",
        "name",
        "timestamp",
        "session_index",
    ]


async def test_upserting_twice_keeps_one_row_per_event(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """Saving an entity writes its events again, and they are not doubled."""
    book = _renamed(a_book("1"))

    await upsert_events(postgres_sample_world.codecs, conn, event_table, book)
    await upsert_events(postgres_sample_world.codecs, conn, event_table, book)

    assert await _count(conn, event_table) == 2


async def test_events_come_back_newest_first(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """With what was recorded about each."""
    book = _renamed(a_book("1"))
    await upsert_events(postgres_sample_world.codecs, conn, event_table, book)

    events = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Book", EntityId("1")
    )

    assert [(e.kind, e.entity_version, e.session_index) for e in events] == [
        (EventKind.UPDATE, 2, 1),
        (EventKind.CREATE, 1, 0),
    ]
    assert events[0].timestamp == _LATER
    assert events[0].source == SAMPLE_EVENT_SOURCE
    assert events[0].context_str == "tester"
    assert events[0].entity_type == "Book"
    assert "Dune Messiah" in events[0].data


async def test_events_are_found_by_their_mutation(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """A mutation's events, of whichever entities it touched."""
    book = _renamed(a_book("1"))
    await upsert_events(postgres_sample_world.codecs, conn, event_table, book)
    renaming = book.events[-1].mutation_id

    events = await find_entity_events_by_mutation_id(
        postgres_sample_world.codecs, conn, event_table, renaming
    )
    none = await find_entity_events_by_mutation_id(
        postgres_sample_world.codecs, conn, event_table, MutationId.new()
    )

    assert [e.kind for e in events] == [EventKind.UPDATE]
    assert none == []


async def test_entities_of_different_types_keep_their_own_events(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """The library and the shelf both have id 1, and their events do not mix."""
    shelf = await postgres_sample_world.new_shelf()

    library_events = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Library", shelf.parent_ref_id
    )
    shelf_events = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Shelf", shelf.ref_id
    )

    assert shelf.ref_id == shelf.parent_ref_id
    assert [e.entity_type for e in library_events] == ["Library"]
    assert [e.entity_type for e in shelf_events] == ["Shelf"]


async def test_removing_deletes_only_that_entitys_events(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """Other entities, even with the same id, keep theirs."""
    await postgres_sample_world.new_shelf()

    await remove_events(conn, event_table, "Shelf", EntityId("1"))

    assert (
        await find_entity_events_by_timestamp_desc(
            postgres_sample_world.codecs, conn, event_table, "Shelf", EntityId("1")
        )
        == []
    )
    assert (
        len(
            await find_entity_events_by_timestamp_desc(
                postgres_sample_world.codecs,
                conn,
                event_table,
                "Library",
                EntityId("1"),
            )
        )
        == 1
    )


async def test_a_removed_entity_leaves_a_tombstone(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """One row that says it was removed, when and by whom."""
    ctx = sample_ctx(_LATER, as_whom="librarian")

    await insert_removed_entity_event(
        postgres_sample_world.codecs, conn, event_table, ctx, "Book", EntityId("9")
    )

    (tombstone,) = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Book", EntityId("9")
    )
    assert tombstone.kind is EventKind.REMOVED
    assert tombstone.entity_version == -1
    assert tombstone.session_index == -1
    assert tombstone.mutation_id == ctx.mutation_id
    assert tombstone.timestamp == _LATER
    assert tombstone.context_str == "librarian"
    assert tombstone.data == "{}"


async def test_an_optional_frame_arg_is_encoded_by_its_value(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """The declared type, `Isbn | None`, and the value's own both encode it."""
    book = a_book("1", genre=Genre.SCIENCE)

    await upsert_events(postgres_sample_world.codecs, conn, event_table, book)

    (created,) = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Book", EntityId("1")
    )
    assert '"isbn": "9780441013593"' in created.data
    assert '"genre": "science"' in created.data


async def test_the_same_change_to_entities_of_different_types_keeps_both(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """A library and its shelf, both id 1, archived at once, keep their events."""
    at_once = sample_ctx(_LATER)
    library = (
        Library.new_library(sample_ctx(), "Ana")
        .assign_ref_id(EntityId("1"))
        .mark_archived(at_once, ArchivalReason.CLOSED)
    )
    shelf = (
        Shelf.new_shelf(sample_ctx(), EntityId("1"))
        .assign_ref_id(EntityId("1"))
        .mark_archived(at_once, ArchivalReason.CLOSED)
    )

    await upsert_events(postgres_sample_world.codecs, conn, event_table, library)
    await upsert_events(postgres_sample_world.codecs, conn, event_table, shelf)

    for entity_type in ["Library", "Shelf"]:
        events = await find_entity_events_by_timestamp_desc(
            postgres_sample_world.codecs, conn, event_table, entity_type, EntityId("1")
        )
        assert [e.kind for e in events] == [EventKind.ARCHIVE, EventKind.CREATE]


async def test_a_frame_arg_whose_declared_type_has_no_encoder_uses_its_value(
    postgres_sample_world: PostgresSampleWorld,
    conn: AsyncConnection,
    event_table: Table,
) -> None:
    """A value declared as no type the registry knows is encoded as what it is."""
    book = a_book("1")
    (created,) = book.events
    vague = dataclasses.replace(
        created, frame_args={"isbn": (Isbn("9780441013593"), _Unknown)}  # type: ignore[dict-item]
    )

    await upsert_events(
        postgres_sample_world.codecs,
        conn,
        event_table,
        dataclasses.replace(book, events=[vague]),
    )

    (found,) = await find_entity_events_by_timestamp_desc(
        postgres_sample_world.codecs, conn, event_table, "Book", EntityId("1")
    )
    assert '"isbn": "9780441013593"' in found.data


class _Unknown:
    """A type the registry has no encoder for."""
