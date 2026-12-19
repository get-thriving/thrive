"""A real SQLite database for the sample domain, for the framework's storage tests.

Thrive's `World` builds its database from the migrations. The sample domain has
none, so its tables are built from its entities, the way a repository builds a
table it cannot find, with the one constraint the tests need on top: a book's
name is unique on its shelf. The reviews, a record, have the table and the
repository of `sample_storage`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

import inflection
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.storage.sqlite.connection import SqliteConnection
from jupiter.framework.storage.sqlite.events import build_event_table
from jupiter.framework.storage.sqlite.repository import SqliteEntityRepository
from jupiter.framework.storage.sqlite.storage_engine import SqliteDomainStorageEngine
from jupiter.framework.testing import sample, sample_storage
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_storage import build_review_table
from sqlalchemy import MetaData, UniqueConstraint, func, select


@dataclass(frozen=True)
class SampleWorld:
    """The sample domain on a database of its own."""

    codecs: ModuleExplorerRealmCodecRegistry
    connection: SqliteConnection
    storage_engine: SqliteDomainStorageEngine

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
        tables = sample_metadata().tables
        counts = {}
        async with self.connection.sql_engine.connect() as conn:
            for name in ["library", "shelf", "book", "bookmark", "room", "review"]:
                table = tables[name]
                counts[name] = (
                    await conn.execute(select(func.count()).select_from(table))
                ).scalar_one()
        return counts


def sample_metadata() -> MetaData:
    """The tables of the sample domain."""
    metadata = MetaData()
    for entity_type in [Library, Shelf, Book, Bookmark, Room]:
        SqliteEntityRepository._build_table_for_entity(
            inflection.underscore(entity_type.__name__), metadata, entity_type
        )
    book_table = metadata.tables["book"]
    book_table.append_constraint(UniqueConstraint("shelf_ref_id", "name"))
    build_event_table(book_table, metadata)
    build_review_table(metadata)
    return metadata


@asynccontextmanager
async def sample_world(directory: Path) -> AsyncIterator[SampleWorld]:
    """Make the sample domain's database in a directory, and the engine on it."""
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
        yield SampleWorld(codecs, connection, storage_engine)
    finally:
        await connection.dispose()
