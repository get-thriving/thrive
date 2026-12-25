"""Tests for entities and the links between them."""

import dataclasses

import pytest
from jupiter.framework.base.entity_id import BAD_REF_ID, EntityId
from jupiter.framework.base.entity_link import EntityLink as CompositeEntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    FIRST_VERSION,
    BranchEntity,
    ContainsMany,
    EntityLink,
    IsEntityLinkStd,
    IsFieldRefId,
    IsOneOfRefId,
    IsParentLink,
    IsRefId,
    LeafEntity,
    ParentLink,
    RootEntity,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.event import EventKind
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample_context import SAMPLE_EVENT_SOURCE, sample_ctx
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.value import EnumValue, enum_value

_CREATED = Timestamp.from_components(2026, 6, 15, 9, 0)
_LATER = Timestamp.from_components(2026, 6, 16, 9, 0)
_SHELF = EntityId("5")


@enum_value
class _WhyArchived(EnumValue):
    """Why a book was put away."""

    WORN_OUT = "worn-out"


@entity("Shelf")
class _Loan(LeafEntity):
    """A loan of books, which points at other entities by id."""

    shelf: ParentLink
    book_ref_id: EntityId
    other_book_ref_ids: list[EntityId]
    cover: CompositeEntityLink


def _book(**overrides: object) -> Book:
    args: dict[str, object] = {
        "shelf_ref_id": _SHELF,
        "name": BookName("Dune"),
        "genre": Genre.FICTION,
        "isbn": Isbn("9780441013593"),
        "pages": 412,
        "dimensions": Dimensions(108, 174),
    }
    args.update(overrides)
    return Book.new_book(sample_ctx(_CREATED), **args)  # type: ignore[arg-type]


def test_a_new_entity_is_unsaved_unarchived_and_at_its_first_version() -> None:
    """Creation stamps the times from the context and waits for an id."""
    book = _book()

    assert book.ref_id == BAD_REF_ID
    assert book.version == FIRST_VERSION
    assert not book.archived
    assert book.archival_reason is None
    assert book.archived_time is None
    assert book.created_time == _CREATED
    assert book.last_modified_time == _CREATED
    assert book.parent_ref_id == _SHELF


def test_creation_records_an_event_with_its_arguments() -> None:
    """The event says what made the entity, with what, for whom."""
    ctx = sample_ctx(_CREATED, as_whom="user:1")
    book = Book.new_book(
        ctx, _SHELF, BookName("Dune"), Genre.FICTION, None, 412, Dimensions(1, 1)
    )

    (event,) = book.events
    assert event.kind is EventKind.CREATE
    assert event.name == "new_book"
    assert event.entity_version == FIRST_VERSION
    assert event.timestamp == _CREATED
    assert event.trace_id == ctx.trace_id
    assert event.mutation_id == ctx.mutation_id
    assert event.source == SAMPLE_EVENT_SOURCE
    assert event.context_str == "user:1"
    assert "ctx" not in event.frame_args
    assert event.frame_args["name"] == (BookName("Dune"), BookName)
    assert event.frame_args["pages"] == (412, int)


def test_creation_records_keyword_arguments_too() -> None:
    """Arguments given by name are in the event as well."""
    book = _book()

    assert set(book.events[0].frame_args) == {
        "shelf_ref_id",
        "name",
        "genre",
        "isbn",
        "pages",
        "dimensions",
    }


def test_creation_validates() -> None:
    """The entity's own rules apply when it is made."""
    with pytest.raises(InputValidationError):
        _book(pages=0)


def test_an_update_that_changes_something_is_a_new_version() -> None:
    """The version goes up, the time moves, and an event is added."""
    book = _book()

    updated = book.update(
        sample_ctx(_LATER),
        name=UpdateAction.change_to(BookName("Dune Messiah")),
        genre=UpdateAction.do_nothing(),
    )

    assert updated.name == BookName("Dune Messiah")
    assert updated.genre is Genre.FICTION
    assert updated.version == FIRST_VERSION + 1
    assert updated.created_time == _CREATED
    assert updated.last_modified_time == _LATER
    assert [e.kind for e in updated.events] == [EventKind.CREATE, EventKind.UPDATE]
    assert updated.events[1].entity_version == FIRST_VERSION + 1
    assert updated.events[1].timestamp == _LATER
    # The old version is left as it was.
    assert book.name == BookName("Dune")
    assert [e.kind for e in book.events] == [EventKind.CREATE]


def test_an_update_that_changes_nothing_keeps_the_version() -> None:
    """Nothing changed, so there is no new version."""
    book = _book()

    same = book.update(
        sample_ctx(_LATER),
        name=UpdateAction.change_to(BookName("Dune")),
        genre=UpdateAction.do_nothing(),
    )

    assert same is book
    assert same.version == FIRST_VERSION
    assert same.last_modified_time == _CREATED
    # Nor is there anything to record.
    assert [e.kind for e in book.events] == [EventKind.CREATE]


def test_assign_ref_id_gives_the_saved_id() -> None:
    """The storage hands out ids."""
    book = _book().assign_ref_id(EntityId("12"))

    assert book.ref_id == EntityId("12")


def test_assign_stored_version_moves_the_events_along() -> None:
    """The store says which version the root is at, and the events follow."""
    book = _book().update(
        sample_ctx(_LATER),
        name=UpdateAction.change_to(BookName("Dune Messiah")),
        genre=UpdateAction.do_nothing(),
    )

    stored = book.assign_stored_version(7)

    assert stored.version == 7
    assert [e.entity_version for e in stored.events] == [6, 7]
    # The root it came from is left as it was.
    assert book.version == FIRST_VERSION + 1
    assert [e.entity_version for e in book.events] == [
        FIRST_VERSION,
        FIRST_VERSION + 1,
    ]


def test_archiving_marks_the_reason_time_and_event() -> None:
    """An archived entity says why and when."""
    book = _book()

    archived = book.mark_archived(sample_ctx(_LATER), _WhyArchived.WORN_OUT)

    assert archived.archived
    assert archived.archived_time == _LATER
    assert archived.archival_reason == "worn-out"
    assert archived.get_archival_reason(_WhyArchived) is _WhyArchived.WORN_OUT
    assert archived.version == FIRST_VERSION + 1
    assert archived.events[-1].kind is EventKind.ARCHIVE
    assert archived.events[-1].frame_args == {"reason": ("worn-out", str)}
    assert archived.is_safe_to_archive


def test_an_unarchived_entity_has_no_archival_reason() -> None:
    """No reason without archiving."""
    assert _book().get_archival_reason(_WhyArchived) is None


def test_equality_ignores_the_bookkeeping() -> None:
    """Two versions of an entity with the same data are equal."""
    book = _book()

    assert dataclasses.replace(book, version=7, events=[]) == book
    assert dataclasses.replace(book, pages=1) != book


def test_the_parent_type_name_is_the_one_declared() -> None:
    """`@entity("Shelf")` makes a book a child of a shelf."""
    assert Book.parent_type_name() == "Shelf"


def test_a_root_has_no_parent() -> None:
    """A root entity has no parent link to read."""
    library = Library.new_library(sample_ctx(), "Ana")

    with pytest.raises(Exception, match="needs to define a ParentLink"):
        _ = library.parent_ref_id


def test_a_root_cannot_have_a_parent_link() -> None:
    """Roots are at the top."""
    with pytest.raises(Exception, match="has a ParentLink but is a RootEntity"):

        @entity
        class _Bad(RootEntity):
            parent: ParentLink


def test_a_root_cannot_be_given_a_parent_type() -> None:
    """`@entity("X")` is for entities with a parent."""
    with pytest.raises(TypeError):

        @entity("Library")  # type: ignore[type-var]
        class _Bad(RootEntity):
            pass


def test_a_child_needs_exactly_one_parent_link() -> None:
    """Zero or two parents is a mistake in the domain."""
    with pytest.raises(Exception, match="needs to define a ParentLink"):

        @entity("Shelf")
        class _NoParent(LeafEntity):
            pass

    with pytest.raises(Exception, match="more than one ParentLink"):

        @entity("Shelf")
        class _TwoParents(LeafEntity):
            shelf: ParentLink
            other_shelf: ParentLink


def test_a_child_needs_a_parent_type_name() -> None:
    """A plain `@entity` is for roots only."""
    with pytest.raises(Exception, match="must use @entity"):

        @entity
        class _Bad(BranchEntity):
            shelf: ParentLink


def test_a_link_filters_by_fields_the_target_has() -> None:
    """Links are checked when the domain is defined."""
    link = ContainsMany(
        Book, shelf_ref_id=IsRefId(), genre=Genre.FICTION, isbn=Isbn("9780441013593")
    )

    assert link.filters == {
        "shelf_ref_id": IsRefId(),
        "genre": Genre.FICTION,
        "isbn": Isbn("9780441013593"),
    }


@pytest.mark.parametrize(
    "filters",
    [
        {"no_such_field": IsRefId()},
        {"genre": Isbn("9780441013593")},
        {"isbn": Genre.FICTION},
        {"isbn": IsRefId()},
        {"shelf_ref_id": Genre.FICTION},
        {"pages": IsRefId()},
        {"name": Isbn("9780441013593")},
        {"name": IsEntityLinkStd("Book")},
        {"genre": _WhyArchived.WORN_OUT},
    ],
)
def test_a_link_with_a_bad_filter_fails_at_once(filters: dict[str, object]) -> None:
    """A filter on a missing field, or of the wrong kind, is refused."""
    with pytest.raises(
        Exception, match="does not have a field|not correct|not supported"
    ):
        EntityLink(Book, **filters)  # type: ignore[arg-type]


def test_an_optional_field_can_be_filtered_by_none() -> None:
    """Asking for books with no ISBN is fine, and passes through."""
    link = EntityLink(Book, isbn=None)

    assert link.get_for_entity(_book()) == {"isbn": None}


def test_a_required_field_cannot_be_filtered_by_none() -> None:
    """Every book has a name."""
    with pytest.raises(Exception, match="not correct"):
        EntityLink(Book, name=None)


def _loan(other_book_ref_ids: list[EntityId]) -> _Loan:
    return _Loan._create(
        sample_ctx(),
        shelf=ParentLink(_SHELF),
        name=BookName("A loan"),
        book_ref_id=EntityId("3"),
        other_book_ref_ids=other_book_ref_ids,
        cover=CompositeEntityLink.std("Book", EntityId("3")),
    ).assign_ref_id(EntityId("9"))


def test_get_for_entity_fills_ids_from_the_entity_it_is_asked_for() -> None:
    """The entity's own id, and links built from it, fill the filters."""
    book = _book().assign_ref_id(EntityId("2"))
    link = EntityLink(_Loan, book_ref_id=IsRefId(), cover=IsEntityLinkStd("Book"))

    assert link.get_for_entity(book) == {
        "book_ref_id": EntityId("2"),
        "cover": CompositeEntityLink.std("Book", EntityId("2")),
    }


def test_get_for_entity_fills_from_the_parent_and_the_fields() -> None:
    """The parent and named fields of the entity give ids, and values pass as is."""
    link = EntityLink(
        Book,
        shelf_ref_id=IsParentLink(),
        ref_id=IsOneOfRefId("other_book_ref_ids"),
        genre=Genre.FICTION,
    )

    assert link.get_for_entity(_loan([EntityId("4"), EntityId("6")])) == {
        "shelf_ref_id": _SHELF,
        "ref_id": [EntityId("4"), EntityId("6")],
        "genre": Genre.FICTION,
    }


def test_get_for_entity_reads_one_id_from_a_field() -> None:
    """A filter can take an id from any field of the entity."""
    link = EntityLink(Book, ref_id=IsFieldRefId("book_ref_id"))

    assert link.get_for_entity(_loan([])) == {"ref_id": EntityId("3")}


def test_get_for_entity_leaves_out_an_empty_list_of_ids() -> None:
    """No ids to look for filters nothing, so the filter goes."""
    link = EntityLink(Book, ref_id=IsOneOfRefId("other_book_ref_ids"))

    assert link.get_for_entity(_loan([])) == {}


def test_get_for_entity_refuses_a_field_of_the_wrong_kind() -> None:
    """A field that holds no ids cannot be used for ids."""
    with pytest.raises(Exception, match="Invalid type of filter"):
        EntityLink(Book, ref_id=IsFieldRefId("name")).get_for_entity(_loan([]))
    with pytest.raises(Exception, match="Invalid type of filter"):
        EntityLink(Book, ref_id=IsOneOfRefId("book_ref_id")).get_for_entity(_loan([]))


def test_a_parent_link_reads_as_its_id() -> None:
    """Parent links are ids underneath."""
    assert ParentLink(EntityId("8")).as_int() == 8


@entity("Shelf")
class _Tally(LeafEntity):
    """A count kept on a shelf, with a field only named by its type."""

    shelf: ParentLink
    count: int
    kind: "Genre"

    @update_entity_action
    def bump(self, ctx: DomainContext, by: int) -> "_Tally":
        """Count twice what is given."""
        doubled = by * 2
        return self._new_version(ctx, count=self.count + doubled)


def test_an_action_records_its_arguments_and_not_its_locals() -> None:
    """The event says what the action was asked, not how it worked it out."""
    tally = _Tally._create(
        sample_ctx(_CREATED),
        shelf=ParentLink(_SHELF),
        name=EntityName("Loans"),
        count=0,
        kind=Genre.FICTION,
    )

    bumped = tally.bump(sample_ctx(_LATER), 2)

    assert bumped.count == 4
    assert bumped.events[-1].frame_args == {"by": (2, int)}


def test_a_field_only_named_by_its_type_cannot_be_filtered_by() -> None:
    """Its type cannot be checked."""
    with pytest.raises(Exception, match="virtual field"):
        EntityLink(_Tally, kind=Genre.FICTION)


def test_get_for_entity_refuses_a_list_of_what_are_not_ids() -> None:
    """Only ids are looked for among others."""
    loan = dataclasses.replace(_loan([]), other_book_ref_ids=["3"])  # type: ignore[list-item]

    with pytest.raises(Exception, match="Invalid type of filter"):
        EntityLink(Book, ref_id=IsOneOfRefId("other_book_ref_ids")).get_for_entity(loan)


def test_an_entity_not_made_by_the_decorator_has_no_parent_type() -> None:
    """`@entity("X")` is what names it."""

    class _Bare(LeafEntity):
        pass

    with pytest.raises(AttributeError, match="does not have a parent type name"):
        _Bare.parent_type_name()


def test_most_crowns_are_not_nested_in_their_own_kind() -> None:
    """Only those that say so are, like a room in a room."""
    assert Book.nested_under() is None
