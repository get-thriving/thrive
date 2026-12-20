"""Tests for the SQLite repositories of entities."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import RootEntity, entity
from jupiter.framework.event import EventKind
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
)
from jupiter.framework.storage.sqlite.repository import SqliteEntityRepository
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import SqliteSampleWorld
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.value import EnumValue, enum_value
from sqlalchemy import MetaData

_LATER = Timestamp.from_components(2026, 6, 16, 9, 0)


@enum_value
class _WhyArchived(EnumValue):
    """Why a book was put away."""

    WORN_OUT = "worn-out"
    LOST = "lost"
    LENT = "lent"


async def test_create_saves_and_assigns_an_id(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """The database hands out the id, and the entity loads back the same."""
    shelf = await sqlite_sample_world.new_shelf()

    book = await sqlite_sample_world.new_book(shelf)

    assert book.ref_id != EntityId("bad-entity-id")
    async with sqlite_sample_world.uow() as uow:
        loaded = await uow.get_for(Book).load_by_id(book.ref_id)
    assert loaded == book
    assert loaded.isbn == Isbn("9780441013593")


async def test_create_refuses_an_entity_that_has_an_id(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Saved entities are saved, not created again."""
    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(Exception, match="ref_id already set"):
            await uow.get_for(Book).create(a_book("7"))


async def test_create_refuses_a_duplicate(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """A constraint broken is an already-exists error, and the rest goes on."""
    shelf = await sqlite_sample_world.new_shelf()
    await sqlite_sample_world.new_book(shelf, "Dune")

    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(EntityAlreadyExistsError, match="with name Dune"):
            await uow.get_for(Book).create(
                a_book(None, "Dune", shelf_ref_id=shelf.ref_id.the_id)
            )
        other = await uow.get_for(Book).create(
            a_book(None, "Emma", shelf_ref_id=shelf.ref_id.the_id)
        )

    async with sqlite_sample_world.uow() as uow:
        assert await uow.get_for(Book).load_by_id(other.ref_id) == other


async def test_save_writes_a_new_version(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """What changed is stored."""
    book = await sqlite_sample_world.new_book(await sqlite_sample_world.new_shelf())

    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.update(
                sample_ctx(_LATER),
                name=UpdateAction.change_to(BookName("Dune Messiah")),
                genre=UpdateAction.change_to(Genre.SCIENCE),
            )
        )
    async with sqlite_sample_world.uow() as uow:
        loaded = await uow.get_for(Book).load_by_id(book.ref_id)

    assert loaded.name == BookName("Dune Messiah")
    assert loaded.genre is Genre.SCIENCE
    assert loaded.version == book.version + 1
    assert loaded.last_modified_time == _LATER


async def test_save_refuses_a_duplicate(sqlite_sample_world: SqliteSampleWorld) -> None:
    """Renaming into another book's name breaks the constraint."""
    shelf = await sqlite_sample_world.new_shelf()
    await sqlite_sample_world.new_book(shelf, "Dune")
    emma = await sqlite_sample_world.new_book(shelf, "Emma")

    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(EntityAlreadyExistsError):
            await uow.get_for(Book).save(
                emma.update(
                    sample_ctx(_LATER),
                    name=UpdateAction.change_to(BookName("Dune")),
                    genre=UpdateAction.do_nothing(),
                )
            )


async def test_save_refuses_what_is_not_there(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """An entity that was never created cannot be saved."""
    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Book).save(a_book("404"))


async def test_load_misses_an_unknown_id(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """A missing entity is an error, or nothing when asked for optionally."""
    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Book).load_by_id(EntityId("404"))
        assert await uow.get_for(Book).load_optional_by_id(EntityId("404")) is None


async def test_archived_entities_are_hidden_unless_asked_for(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """By reason, by reasons, or all of them."""
    book = await sqlite_sample_world.new_book(await sqlite_sample_world.new_shelf())
    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.mark_archived(sample_ctx(_LATER), _WhyArchived.WORN_OUT)
        )

    async with sqlite_sample_world.uow() as uow:
        repo = uow.get_for(Book)
        assert await repo.load_optional_by_id(book.ref_id) is None
        assert (await repo.load_by_id(book.ref_id, allow_archived=True)).archived
        assert await repo.load_by_id(book.ref_id, allow_archived=_WhyArchived.WORN_OUT)
        assert await repo.load_by_id(
            book.ref_id, allow_archived=[_WhyArchived.LOST, _WhyArchived.WORN_OUT]
        )
        assert (
            await repo.load_optional_by_id(
                book.ref_id, allow_archived=_WhyArchived.LOST
            )
            is None
        )
        assert (
            await repo.load_optional_by_id(
                book.ref_id, allow_archived=[_WhyArchived.LOST, _WhyArchived.LENT]
            )
            is None
        )


async def test_find_all_of_a_parent(sqlite_sample_world: SqliteSampleWorld) -> None:
    """Crowns are found under their parent, archived ones when asked."""
    shelf = await sqlite_sample_world.new_shelf()
    other_shelf = await sqlite_sample_world.new_shelf("Bo")
    dune = await sqlite_sample_world.new_book(shelf, "Dune")
    emma = await sqlite_sample_world.new_book(shelf, "Emma")
    await sqlite_sample_world.new_book(other_shelf, "Ulysses")
    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            emma.mark_archived(sample_ctx(_LATER), _WhyArchived.LOST)
        )

    async with sqlite_sample_world.uow() as uow:
        repo = uow.get_for(Book)
        live = await repo.find_all(shelf.ref_id)
        everything = await repo.find_all(shelf.ref_id, allow_archived=True)
        lost = await repo.find_all(shelf.ref_id, allow_archived=_WhyArchived.LOST)
        either = await repo.find_all(
            shelf.ref_id, allow_archived=[_WhyArchived.LOST, _WhyArchived.LENT]
        )
        only_emma = await repo.find_all(
            shelf.ref_id, allow_archived=True, filter_ref_ids=[emma.ref_id]
        )

    assert [b.name.the_name for b in live] == ["Dune"]
    assert {b.name.the_name for b in everything} == {"Dune", "Emma"}
    assert {b.name.the_name for b in lost} == {"Dune", "Emma"}
    assert {b.name.the_name for b in either} == {"Dune", "Emma"}
    assert [b.ref_id for b in only_emma] == [emma.ref_id]
    assert dune in live


async def test_find_all_of_the_roots(sqlite_sample_world: SqliteSampleWorld) -> None:
    """Roots have no parent to look under."""
    await sqlite_sample_world.new_shelf("Ana")
    await sqlite_sample_world.new_shelf("Bo")

    async with sqlite_sample_world.uow() as uow:
        libraries = await uow.get_for(Library).find_all()
        first = await uow.get_for(Library).find_all(filter_ref_ids=[EntityId("1")])
        archived_too = await uow.get_for(Library).find_all(
            allow_archived=[_WhyArchived.LOST]
        )
        by_reason = await uow.get_for(Library).find_all(
            allow_archived=_WhyArchived.LOST
        )

    assert sorted(lib.owner for lib in libraries) == ["Ana", "Bo"]
    assert [lib.owner for lib in first] == ["Ana"]
    assert len(archived_too) == len(by_reason) == 2


async def test_find_all_generic_filters_by_fields(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Values, enums, ids and lists of ids filter the rows."""
    shelf = await sqlite_sample_world.new_shelf()
    dune = await sqlite_sample_world.new_book(shelf, "Dune", genre=Genre.FICTION)
    emma = await sqlite_sample_world.new_book(
        shelf, "Emma", genre=Genre.FICTION, isbn=None
    )
    cosmos = await sqlite_sample_world.new_book(shelf, "Cosmos", genre=Genre.SCIENCE)

    async with sqlite_sample_world.uow() as uow:
        repo = uow.get_for(Book)
        fiction = await repo.find_all_generic(
            parent_ref_id=shelf.ref_id, genre=Genre.FICTION
        )
        by_isbn = await repo.find_all_generic(isbn=Isbn("9780441013593"))
        by_ids = await repo.find_all_generic(ref_id=[dune.ref_id, cosmos.ref_id])
        by_pages = await repo.find_all_generic(pages=412)
        by_no_ids = await repo.find_all_generic(ref_id=[])

    assert {b.ref_id for b in fiction} == {dune.ref_id, emma.ref_id}
    assert {b.ref_id for b in by_isbn} == {dune.ref_id, cosmos.ref_id}
    assert {b.ref_id for b in by_ids} == {dune.ref_id, cosmos.ref_id}
    assert len(by_pages) == 3
    assert by_no_ids == []


async def test_find_all_generic_hides_archived_unless_asked(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """The same archival rules as the other finds."""
    shelf = await sqlite_sample_world.new_shelf()
    book = await sqlite_sample_world.new_book(shelf)
    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.mark_archived(sample_ctx(_LATER), _WhyArchived.LENT)
        )

    async with sqlite_sample_world.uow() as uow:
        repo = uow.get_for(Book)
        assert await repo.find_all_generic(parent_ref_id=shelf.ref_id) == []
        assert len(await repo.find_all_generic(allow_archived=True)) == 1
        assert len(await repo.find_all_generic(allow_archived=_WhyArchived.LENT)) == 1
        assert len(await repo.find_all_generic(allow_archived=[_WhyArchived.LENT])) == 1


async def test_find_summary_is_light(sqlite_sample_world: SqliteSampleWorld) -> None:
    """Only ids, modification times and archival, for the indexers."""
    shelf = await sqlite_sample_world.new_shelf()
    dune = await sqlite_sample_world.new_book(shelf, "Dune")
    emma = await sqlite_sample_world.new_book(shelf, "Emma")
    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            emma.mark_archived(sample_ctx(_LATER), _WhyArchived.LOST)
        )

    async with sqlite_sample_world.uow() as uow:
        repo = uow.get_for(Book)
        live = await repo.find_summary(shelf.ref_id)
        everything = await repo.find_summary(shelf.ref_id, allow_archived=True)
        lost = await repo.find_summary(shelf.ref_id, allow_archived=_WhyArchived.LOST)
        listed = await repo.find_summary(
            shelf.ref_id, allow_archived=[_WhyArchived.LOST]
        )
        only_dune = await repo.find_summary(shelf.ref_id, filter_ref_ids=[dune.ref_id])
        roots = await uow.get_for(Library).find_summary()

    assert [(s.ref_id, s.archived) for s in live] == [(dune.ref_id, False)]
    assert {(s.ref_id, s.archived) for s in everything} == {
        (dune.ref_id, False),
        (emma.ref_id, True),
    }
    assert len(lost) == len(listed) == 2
    assert [s.ref_id for s in only_dune] == [dune.ref_id]
    assert everything[0].last_modified_time is not None
    assert len(roots) == 1


async def test_find_summary_of_a_child_needs_its_parent(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Only roots can be summarised across the whole table."""
    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(ValueError, match="requires parent_ref_id"):
            await uow.get_for(Book).find_summary()


async def test_remove_deletes_and_leaves_a_tombstone(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """The row and its events go, and a removal event is left."""
    book = await sqlite_sample_world.new_book(await sqlite_sample_world.new_shelf())

    async with sqlite_sample_world.uow() as uow:
        removed = await uow.get_for(Book).remove(sample_ctx(_LATER), book.ref_id)
    assert removed == book

    async with sqlite_sample_world.uow() as uow:
        assert await uow.get_for(Book).load_optional_by_id(book.ref_id) is None
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Book).remove(sample_ctx(_LATER), book.ref_id)


async def test_the_id_of_a_removed_entity_is_never_given_again(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Not even when it was the newest, as SQLite would on its own.

    Whatever still points at the removed one must not point at a new one.
    """
    shelf = await sqlite_sample_world.new_shelf()
    first = await sqlite_sample_world.new_book(shelf)
    newest = await sqlite_sample_world.new_book(shelf, "Emma")

    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).remove(sample_ctx(_LATER), newest.ref_id)
        await uow.get_for(Book).remove(sample_ctx(_LATER), first.ref_id)
    after = await sqlite_sample_world.new_book(shelf, "Persuasion")

    assert after.ref_id.as_int() == newest.ref_id.as_int() + 1


async def test_a_trunk_is_found_and_removed_by_its_parent(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """There is one shelf per library."""
    shelf = await sqlite_sample_world.new_shelf()
    library_ref_id = shelf.parent_ref_id

    async with sqlite_sample_world.uow() as uow:
        assert await uow.get_for(Shelf).load_by_parent(library_ref_id) == shelf
        removed = await uow.get_for(Shelf).remove_by_parent(
            sample_ctx(_LATER), library_ref_id
        )
    assert removed == shelf

    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Shelf).load_by_parent(library_ref_id)
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Shelf).remove_by_parent(
                sample_ctx(_LATER), library_ref_id
            )


async def test_creation_and_changes_are_kept_as_events(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Each event of an entity is a row of the events table."""
    book = await sqlite_sample_world.new_book(await sqlite_sample_world.new_shelf())
    async with sqlite_sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.mark_archived(sample_ctx(_LATER), _WhyArchived.LOST)
        )

    async with sqlite_sample_world.storage_engine.get_unit_of_work() as uow:
        repo = uow.get_for(Book)
        assert isinstance(repo, SqliteEntityRepository)
        rows = (
            await repo._connection.execute(
                repo._event_table.select().where(
                    repo._event_table.c.entity_type == "Book"
                )
            )
        ).all()

    assert [(r.kind, r.entity_version) for r in rows] == [
        (EventKind.CREATE.value, 1),
        (EventKind.ARCHIVE.value, 2),
    ]


def test_a_table_is_built_from_an_entitys_fields() -> None:
    """Each kind of field gets a column of its kind, and the parent a foreign key."""
    metadata = MetaData()

    table = SqliteEntityRepository._build_table_for_entity("book", metadata, Book)

    columns = {c.name: c for c in table.columns}
    assert set(columns) >= {
        "ref_id",
        "version",
        "archived",
        "archival_reason",
        "shelf_ref_id",
        "name",
        "genre",
        "isbn",
        "pages",
        "dimensions",
    }
    assert columns["isbn"].nullable
    assert not columns["pages"].nullable
    assert [fk.target_fullname for fk in columns["shelf_ref_id"].foreign_keys] == [
        "shelf.ref_id"
    ]


def test_a_table_cannot_be_built_for_an_unsupported_field() -> None:
    """A field the storage does not know how to keep is refused."""

    @entity
    class _Strange(RootEntity):
        thing: complex

    with pytest.raises(Exception, match="Unsupported field type"):
        SqliteEntityRepository._build_table_for_entity("strange", MetaData(), _Strange)
