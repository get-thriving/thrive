"""A real database for the sample domain, for the framework's storage tests.

The sample domain lives on SQLite (`sample_world`) or on Postgres
(`postgres_sample_world`, on a `PostgresServer`), with the same tables. See
ADR 0027.

A project's test world builds its database from its migrations. The sample domain has
none, so its tables are built from its entities, the way a repository builds a
table it cannot find, with the one constraint the tests need on top: a book's
name is unique on its shelf. The reviews, a record, have the table and the
repository of `sample_storage` (SQLite) and `sample_postgres_storage` (Postgres).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

import inflection
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.postgres import events as postgres_events
from jupiter.framework.storage.postgres.connection import PostgresConnection
from jupiter.framework.storage.postgres.repository import PostgresEntityRepository
from jupiter.framework.storage.postgres.storage_engine import (
    PostgresDomainStorageEngine,
)
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.storage.sqlite import events as sqlite_events
from jupiter.framework.storage.sqlite.connection import SqliteConnection
from jupiter.framework.storage.sqlite.repository import SqliteEntityRepository
from jupiter.framework.storage.sqlite.storage_engine import SqliteDomainStorageEngine
from jupiter.framework.testing import sample, sample_postgres_storage, sample_storage
from jupiter.framework.testing.postgres_server import PostgresServer
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.display import Display
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_postgres_storage import (
    build_postgres_review_table,
)
from jupiter.framework.testing.sample_storage import build_review_table
from jupiter.framework.testing.storage_backend import Backend
from sqlalchemy import MetaData, UniqueConstraint, func, select

_ConnectionT = TypeVar("_ConnectionT", SqliteConnection, PostgresConnection)
_StorageEngineT = TypeVar(
    "_StorageEngineT", SqliteDomainStorageEngine, PostgresDomainStorageEngine
)


@dataclass(frozen=True)
class SampleWorld(Generic[_ConnectionT, _StorageEngineT]):
    """The sample domain on a database of its own."""

    backend: Backend
    codecs: ModuleExplorerRealmCodecRegistry
    connection: _ConnectionT
    storage_engine: _StorageEngineT

    @asynccontextmanager
    async def uow(self) -> AsyncIterator[DomainUnitOfWork]:
        """A unit of work, committed when the block ends without an error."""
        async with self.storage_engine.get_unit_of_work() as uow:
            yield uow

    async def new_shelf(self, owner: str = "Ana") -> Shelf:
        """A library with its shelf, saved, and the shelf."""
        async with self.uow() as uow:
            library = await uow.get_for(Library).create(
                Library.new_library(sample_ctx(), owner)
            )
            return await uow.get_for(Shelf).create(
                Shelf.new_shelf(sample_ctx(), library.ref_id)
            )

    async def new_library_card(
        self, library_ref_id: EntityId, number: int
    ) -> LibraryCard:
        """The card of a library, saved."""
        async with self.uow() as uow:
            return await uow.get_for(LibraryCard).create(
                LibraryCard.new_library_card(sample_ctx(), library_ref_id, number)
            )

    async def new_book(
        self,
        shelf: Shelf,
        name: str = "Dune",
        genre: Genre = Genre.FICTION,
        isbn: str | None = "9780441013593",
    ) -> Book:
        """A book on a shelf, saved."""
        async with self.uow() as uow:
            return await uow.get_for(Book).create(
                a_book(
                    None,
                    name=name,
                    shelf_ref_id=shelf.ref_id.the_id,
                    genre=genre,
                    isbn=isbn,
                )
            )

    async def new_room(
        self, shelf: Shelf, name: str, inside: Room | None = None
    ) -> Room:
        """A room of the shelf's library, saved, in another room or in none."""
        async with self.uow() as uow:
            return await uow.get_for(Room).create(
                Room.new_room(
                    sample_ctx(),
                    shelf.parent_ref_id,
                    EntityName(name),
                    None if inside is None else inside.ref_id,
                )
            )

    async def new_display(self, room: Room, name: str) -> Display:
        """A display in a room, saved."""
        async with self.uow() as uow:
            return await uow.get_for(Display).create(
                Display.new_display(sample_ctx(), room.ref_id, EntityName(name))
            )

    async def new_bookmark(self, book: Book, page: int = 7) -> Bookmark:
        """A bookmark of a book, saved."""
        async with self.uow() as uow:
            return await uow.get_for(Bookmark).create(
                Bookmark.new_bookmark(
                    sample_ctx(), book.parent_ref_id, book.ref_id, page
                )
            )

    async def new_review(self, book: Book, reader: str, stars: int = 5) -> Review:
        """A review of a book, saved."""
        async with self.uow() as uow:
            return await uow.get_for_record(Review).create(
                Review.new_review(sample_ctx(), book.ref_id, reader, stars)
            )

    async def left(self) -> dict[str, int]:
        """How many rows each table of the domain has, archived ones included."""
        tables = sample_metadata(self.backend).tables
        counts = {}
        async with self.connection.sql_engine.connect() as conn:
            for name in ["library", "shelf", "book", "bookmark", "room", "review"]:
                table = tables[name]
                counts[name] = (
                    await conn.execute(select(func.count()).select_from(table))
                ).scalar_one()
        return counts


SqliteSampleWorld = SampleWorld[SqliteConnection, SqliteDomainStorageEngine]
PostgresSampleWorld = SampleWorld[PostgresConnection, PostgresDomainStorageEngine]
AnySampleWorld = SqliteSampleWorld | PostgresSampleWorld


def sample_metadata(backend: Backend = "sqlite") -> MetaData:
    """The tables of the sample domain, as a backend's repositories build them."""
    metadata = MetaData()
    for entity_type in [Library, LibraryCard, Shelf, Book, Bookmark, Room, Display]:
        name = inflection.underscore(entity_type.__name__)
        if backend == "sqlite":
            SqliteEntityRepository._build_table_for_entity(name, metadata, entity_type)
        else:
            PostgresEntityRepository._build_table_for_entity(
                name, metadata, entity_type
            )
    book_table = metadata.tables["book"]
    book_table.append_constraint(UniqueConstraint("shelf_ref_id", "name"))
    # One card for each library.
    metadata.tables["library_card"].append_constraint(
        UniqueConstraint("library_ref_id")
    )
    if backend == "sqlite":
        sqlite_events.build_event_table(book_table, metadata)
        build_review_table(metadata)
    else:
        postgres_events.build_event_table(book_table, metadata)
        build_postgres_review_table(metadata)
    return metadata


@asynccontextmanager
async def sample_world(directory: Path) -> AsyncIterator[SqliteSampleWorld]:
    """Make the sample domain's SQLite database in a directory, and the engine."""
    db_path = directory / "sample.sqlite"
    connection = SqliteConnection(
        SqliteConnection.Config(
            sqlite_db_url=f"sqlite+aiosqlite:///{db_path}",
            # The sample domain has no migrations: its tables are made below.
            alembic_ini_path=directory / "no-alembic.ini",
            alembic_migrations_path=directory / "no-migrations",
        )
    )
    async with connection.sql_engine.begin() as conn:
        await conn.run_sync(sample_metadata().create_all)
    codecs = ModuleExplorerRealmCodecRegistry.build_from_module_root(sample)
    storage_engine = SqliteDomainStorageEngine.build_from_module_root(
        codecs, connection, sample, sample_storage
    )
    await storage_engine.initialize()
    try:
        yield SampleWorld("sqlite", codecs, connection, storage_engine)
    finally:
        await connection.dispose()


async def _build_postgres_template(url: str) -> None:
    connection = PostgresConnection(
        PostgresConnection.Config(url, Path("no-alembic.ini"), Path("no-migrations"))
    )
    try:
        async with connection.sql_engine.begin() as conn:
            await conn.run_sync(sample_metadata("postgres").create_all)
    finally:
        await connection.dispose()


@asynccontextmanager
async def postgres_sample_world(
    server: PostgresServer,
) -> AsyncIterator[PostgresSampleWorld]:
    """Make the sample domain's database on a Postgres server, and the engine.

    The tables are made once per server, in a template, and each world gets a
    copy of it, which it drops when it is done.
    """
    template = await server.template("sample", _build_postgres_template)
    url = await server.database_from(template)
    connection = PostgresConnection(
        # The sample domain has no migrations: its tables are in the template.
        PostgresConnection.Config(url, Path("no-alembic.ini"), Path("no-migrations"))
    )
    codecs = ModuleExplorerRealmCodecRegistry.build_from_module_root(sample)
    storage_engine = PostgresDomainStorageEngine.build_from_module_root(
        codecs, connection, sample, sample_postgres_storage
    )
    await storage_engine.initialize()
    try:
        yield SampleWorld("postgres", codecs, connection, storage_engine)
    finally:
        await connection.dispose()
        await server.drop(url)
