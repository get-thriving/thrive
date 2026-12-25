"""Tests for the realm codec registry built by exploring modules."""

import dataclasses
import json
import types
from datetime import UTC, date, datetime
from itertools import count
from typing import ForwardRef, Generic, TypeVar, cast

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import NOT_USED_NAME, EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.concept import Concept
from jupiter.framework.entity import Entity
from jupiter.framework.errors import MultiInputValidationError
from jupiter.framework.realm.realm import (
    PROVIDE_VIA_REGISTRY,
    CliRealm,
    DatabaseRealm,
    DecoderNotFoundError,
    EncoderNotFoundError,
    EventStoreRealm,
    Realm,
    RealmCodecRegistry,
    RealmDecoder,
    RealmDecodingError,
    RealmEncoder,
    RealmThing,
    WebRealm,
    only_in_realm,
)
from jupiter.framework.realm.standard import (
    ModuleExplorerRealmCodecRegistry,
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
    _StandardCompositeValueDecoder,
    _StandardCompositeValueEncoder,
    _StandardPrimitiveDatabaseDecoder,
    _UpdateActionEventStoreEncoder,
    _UpdateActionWebDecoder,
)
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.catalogue_entry import CatalogueEntry
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.display import Display
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import (
    Isbn,
    IsbnDatabaseDecoder,
    IsbnDatabaseEncoder,
)
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.rename_book import RenameBookArgs
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample.shelve_book import (
    ShelveBookArgs,
    ShelveBookResult,
)
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args
from jupiter.framework.value import (
    AtomicValue,
    CompositeValue,
    EnumValue,
    Value,
    value,
)
from pendulum.date import Date
from pendulum.datetime import DateTime

_ISBN = "9780441013593"
_NOW = Timestamp.from_components(2026, 6, 15, 9, 0)
_module_names = count()


@pytest.fixture(scope="module")
def codecs() -> ModuleExplorerRealmCodecRegistry:
    """The codecs of the sample domain, built once for the module."""
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(sample)


def _module(*things: type) -> types.ModuleType:
    """A module that defines the given classes, as the registry sees it."""
    module = types.ModuleType(f"realm_standard_test_{next(_module_names)}")
    for thing in things:
        thing.__module__ = module.__name__
        setattr(module, thing.__name__, thing)
    return module


def _changes_to(action: UpdateAction[object], expected: object) -> bool:
    return action.should_change and action.just_the_value == expected


def _book() -> Book:
    return Book.new_book(
        sample_ctx(_NOW),
        EntityId("5"),
        BookName("Dune"),
        Genre.FICTION,
        Isbn(_ISBN),
        412,
        Dimensions(108, 174),
    ).assign_ref_id(EntityId("12"))


# Primitives


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(True, True), ("true", True), ("FALSE", False), (1, True), (0, False)],
)
def test_bools_read_from_what_databases_give(
    codecs: RealmCodecRegistry, raw: RealmThing, expected: bool
) -> None:
    """SQLite keeps bools as numbers, and some drivers give text."""
    assert codecs.get_decoder(bool, DatabaseRealm).decode(raw) is expected


@pytest.mark.parametrize("raw", ["yes", 2, 1.0])
def test_bools_refuse_anything_else(
    codecs: RealmCodecRegistry, raw: RealmThing
) -> None:
    """Only the clear spellings of true and false are bools."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(bool, DatabaseRealm).decode(raw)


@pytest.mark.parametrize("raw", [None, "", " null "])
def test_none_reads_from_empty_and_null(
    codecs: RealmCodecRegistry, raw: RealmThing
) -> None:
    """Text columns hold nothing as an empty string or 'null'."""
    assert codecs.get_decoder(type(None), DatabaseRealm).decode(raw) is None
    assert codecs.get_encoder(type(None), DatabaseRealm).encode(raw) is None  # type: ignore[arg-type]


def test_none_refuses_a_value(codecs: RealmCodecRegistry) -> None:
    """Something is not nothing, either way."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(type(None), DatabaseRealm).decode("x")
    with pytest.raises(RealmDecodingError):
        codecs.get_encoder(type(None), DatabaseRealm).encode("x")  # type: ignore[arg-type]


def test_numbers_and_text_keep_their_kinds(codecs: RealmCodecRegistry) -> None:
    """An int is read as one, a float can come as an int, and text is text."""
    assert codecs.get_decoder(int, DatabaseRealm).decode(3) == 3
    assert codecs.get_decoder(float, DatabaseRealm).decode(3) == 3.0
    assert codecs.get_decoder(str, DatabaseRealm).decode("x") == "x"
    for the_type, raw in [(int, "3"), (float, "3.0"), (str, 3)]:
        with pytest.raises(RealmDecodingError):
            codecs.get_decoder(the_type, DatabaseRealm).decode(raw)  # type: ignore[arg-type]


def test_dates_and_times_keep_their_kinds(codecs: RealmCodecRegistry) -> None:
    """Each date and time type reads only itself."""
    a_date = Date(2026, 6, 15)
    a_datetime = DateTime(2026, 6, 15, 9, 0)

    assert codecs.get_decoder(date, DatabaseRealm).decode(a_date) == a_date
    assert codecs.get_decoder(datetime, DatabaseRealm).decode(a_datetime) == a_datetime
    assert codecs.get_decoder(Date, DatabaseRealm).decode(a_date) == a_date
    assert codecs.get_decoder(DateTime, DatabaseRealm).decode(a_datetime) == a_datetime
    for the_type in [date, datetime, Date, DateTime]:
        with pytest.raises(RealmDecodingError):
            codecs.get_decoder(the_type, DatabaseRealm).decode("2026-06-15")


def test_primitives_refuse_structures(codecs: RealmCodecRegistry) -> None:
    """A list is not a primitive."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(str, DatabaseRealm).decode(["x"])


# Values


def test_an_atomic_value_uses_the_codecs_it_defines(codecs: RealmCodecRegistry) -> None:
    """The sample's ISBN codecs are found in its module."""
    assert codecs.db_encode(Isbn(_ISBN)) == _ISBN
    assert codecs.db_decode(Isbn, _ISBN) == Isbn(_ISBN)


def test_a_name_gets_codecs_of_its_own_kind(codecs: RealmCodecRegistry) -> None:
    """Names need no codecs of their own, and decode to their own type."""
    decoded = codecs.db_decode(BookName, " Dune ")

    assert type(decoded) is BookName
    assert decoded == BookName("Dune")


def test_an_enum_is_stored_as_its_value(codecs: RealmCodecRegistry) -> None:
    """Spaces around a stored value are forgiven."""
    assert codecs.db_encode(Genre.HISTORY) == "history"
    assert codecs.db_decode(Genre, " history ") is Genre.HISTORY


@pytest.mark.parametrize("raw", ["poetry", 3])
def test_an_enum_refuses_what_it_does_not_have(
    codecs: RealmCodecRegistry, raw: RealmThing
) -> None:
    """Only the enum's own values decode."""
    with pytest.raises(RealmDecodingError):
        codecs.db_decode(Genre, raw)


@pytest.mark.parametrize("realm", [DatabaseRealm, CliRealm, WebRealm])
def test_a_composite_value_is_a_dict_of_its_fields(
    codecs: RealmCodecRegistry, realm: type[DatabaseRealm]
) -> None:
    """Composite values get codecs in every realm."""
    encoded = codecs.get_encoder(Dimensions, realm).encode(Dimensions(108, 174))

    assert encoded == {"width_mm": 108, "height_mm": 174}
    assert codecs.get_decoder(Dimensions, realm).decode(encoded) == Dimensions(108, 174)


@pytest.mark.parametrize(
    "raw",
    [
        json.dumps({"width_mm": 1, "height_mm": 2}),
        json.dumps(json.dumps({"width_mm": 1, "height_mm": 2})),
    ],
)
def test_a_composite_value_reads_from_json_text_in_the_database(
    codecs: RealmCodecRegistry, raw: str
) -> None:
    """Some columns give JSON back as text, even text in text."""
    assert codecs.db_decode(Dimensions, raw) == Dimensions(1, 2)


def _nested(times: int) -> str:
    text = json.dumps({"width_mm": 1, "height_mm": 2})
    for _ in range(times):
        text = json.dumps(text)
    return text


# Text in text is unwrapped a dozen times at most.
_NESTED_TOO_DEEP = _nested(12)


@pytest.mark.parametrize(
    "raw",
    ["not json", "null", json.dumps([1, 2]), {"width_mm": 1}, _NESTED_TOO_DEEP],
    ids=["text", "null", "a-list", "missing-a-field", "nested-too-deep"],
)
def test_a_composite_value_refuses_what_is_not_one(
    codecs: RealmCodecRegistry, raw: RealmThing
) -> None:
    """Text that is not an object, and objects with fields missing, are refused."""
    with pytest.raises(RealmDecodingError):
        codecs.db_decode(Dimensions, raw)


def test_json_text_is_not_parsed_outside_the_database(
    codecs: RealmCodecRegistry,
) -> None:
    """The web sends objects as objects."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(Dimensions, WebRealm).decode(
            json.dumps({"width_mm": 1, "height_mm": 2})
        )


def test_every_shape_of_field_round_trips(codecs: RealmCodecRegistry) -> None:
    """Literals, lists, dicts, sets, optionals and the type itself, nested."""
    entry = CatalogueEntry(
        wing="east",
        keywords=["spice", "desert"],
        copies_by_branch={"central": 2},
        genres={Genre.FICTION},
        note=None,
        see_also=[
            CatalogueEntry(
                wing="west",
                keywords=[],
                copies_by_branch={},
                genres=set(),
                note="Sequel",
                see_also=[],
            )
        ],
    )

    encoded = codecs.db_encode(entry)

    assert encoded == {
        "wing": "east",
        "keywords": ["spice", "desert"],
        "copies_by_branch": {"central": 2},
        "genres": ["fiction"],
        "note": None,
        "see_also": [
            {
                "wing": "west",
                "keywords": [],
                "copies_by_branch": {},
                "genres": [],
                "note": "Sequel",
                "see_also": [],
            }
        ],
    }
    assert codecs.db_decode(CatalogueEntry, encoded) == entry


def test_fields_read_from_lenient_shapes(codecs: RealmCodecRegistry) -> None:
    """Lists and dicts can come as JSON text, a list as one item, a missing optional as None."""
    decoded = codecs.db_decode(
        CatalogueEntry,
        {
            "wing": "west",
            "keywords": "solo",
            "copies_by_branch": json.dumps({"central": 1}),
            "genres": json.dumps(["history", "science"]),
            "see_also": [],
        },
    )

    assert decoded.keywords == ["solo"]
    assert decoded.copies_by_branch == {"central": 1}
    assert decoded.genres == {Genre.HISTORY, Genre.SCIENCE}
    assert decoded.note is None


@pytest.mark.parametrize(
    ("field", "raw"),
    [
        ("wing", "north"),
        ("copies_by_branch", "not json"),
        ("copies_by_branch", json.dumps([1])),
        ("copies_by_branch", 3),
        ("note", 3),
    ],
)
def test_fields_refuse_bad_shapes(
    codecs: RealmCodecRegistry, field: str, raw: RealmThing
) -> None:
    """A literal out of its set, a dict that is not one, a union none of whose types fit."""
    good: dict[str, RealmThing] = {
        "wing": "west",
        "keywords": [],
        "copies_by_branch": {},
        "genres": [],
        "note": None,
        "see_also": [],
    }

    with pytest.raises(RealmDecodingError):
        codecs.db_decode(CatalogueEntry, {**good, field: raw})


def test_a_literal_refuses_to_encode_a_value_out_of_its_set(
    codecs: RealmCodecRegistry,
) -> None:
    """Even a value that slipped past the types is caught."""
    entry = CatalogueEntry(
        wing="north",  # type: ignore[arg-type]
        keywords=[],
        copies_by_branch={},
        genres=set(),
        note=None,
        see_also=[],
    )

    with pytest.raises(Exception, match="Expected value to be one of"):
        codecs.db_encode(entry)


# Entities and records


def test_an_entity_is_stored_without_its_events(codecs: RealmCodecRegistry) -> None:
    """The parent is a ref id column, and the events are stored apart."""
    encoded = codecs.db_encode(_book())

    assert isinstance(encoded, dict)
    assert "events" not in encoded
    assert encoded["shelf_ref_id"] == 5
    assert encoded["ref_id"] == 12
    assert encoded["isbn"] == _ISBN
    assert encoded["dimensions"] == {"width_mm": 108, "height_mm": 174}


def test_an_entity_round_trips_through_the_database(codecs: RealmCodecRegistry) -> None:
    """Everything stored comes back, with no events."""
    book = _book()

    decoded = codecs.db_decode(Book, codecs.db_encode(book))

    assert decoded == book
    assert decoded.version == book.version
    assert decoded.last_modified_time == book.last_modified_time
    assert decoded.events == []


def test_the_web_gets_ids_as_text(codecs: RealmCodecRegistry) -> None:
    """Javascript numbers are not to be trusted with ids."""
    encoded = codecs.get_encoder(Book, WebRealm).encode(_book())

    assert isinstance(encoded, dict)
    assert encoded["ref_id"] == "12"
    assert encoded["shelf_ref_id"] == "5"


def test_a_missing_name_reads_as_not_used(codecs: RealmCodecRegistry) -> None:
    """Old rows of entities that had no name still load."""
    encoded = dict(codecs.db_encode(_book()))  # type: ignore[arg-type]
    encoded["name"] = None

    assert codecs.db_decode(Book, encoded).name == NOT_USED_NAME


@pytest.mark.parametrize(
    ("field", "raw"),
    [
        ("ref_id", None),
        ("version", None),
        ("version", "1"),
        ("archived", None),
        ("archived", 0),
        ("archival_reason", None),
        ("archival_reason", 3),
        ("created_time", None),
        ("last_modified_time", None),
        ("archived_time", None),
        ("pages", None),
    ],
)
def test_an_entity_with_a_bad_field_is_refused(
    codecs: RealmCodecRegistry, field: str, raw: RealmThing
) -> None:
    """A missing field (None here) or one of the wrong kind cannot be read."""
    encoded = dict(codecs.db_encode(_book()))  # type: ignore[arg-type]
    if raw is None:
        del encoded[field]
    else:
        encoded[field] = raw

    with pytest.raises(RealmDecodingError):
        codecs.db_decode(Book, encoded)


def test_an_entity_must_be_a_mapping(codecs: RealmCodecRegistry) -> None:
    """A list is not an entity."""
    with pytest.raises(RealmDecodingError):
        codecs.db_decode(Book, [])


def test_a_record_round_trips_through_the_database(codecs: RealmCodecRegistry) -> None:
    """Records keep their times and their parent's id."""
    review = Review.new_review(sample_ctx(_NOW), EntityId("12"), "ana", 4)

    encoded = codecs.db_encode(review)

    assert isinstance(encoded, dict)
    assert encoded["book_ref_id"] == 12
    on_the_web = codecs.get_encoder(Review, WebRealm).encode(review)
    assert isinstance(on_the_web, dict)
    assert on_the_web["book_ref_id"] == "12"
    assert codecs.db_decode(Review, encoded) == review


@pytest.mark.parametrize("field", ["created_time", "last_modified_time", "stars"])
def test_a_record_with_a_missing_field_is_refused(
    codecs: RealmCodecRegistry, field: str
) -> None:
    """Every field is needed."""
    encoded = dict(codecs.db_encode(Review.new_review(sample_ctx(_NOW), EntityId("12"), "ana", 4)))  # type: ignore[arg-type]
    del encoded[field]

    with pytest.raises(RealmDecodingError):
        codecs.db_decode(Review, encoded)


# Use case inputs and outputs


def test_cli_args_decode_field_by_field(codecs: RealmCodecRegistry) -> None:
    """The cli hands over what its parser read."""
    args = codecs.get_decoder(ShelveBookArgs, CliRealm).decode(
        {
            "name": "Dune",
            "genre": "fiction",
            "isbn": None,
            "pages": 412,
            "keywords": ["spice"],
        }
    )

    assert args == ShelveBookArgs(
        name=BookName("Dune"),
        genre=Genre.FICTION,
        isbn=None,
        pages=412,
        keywords=["spice"],
    )


def test_bad_args_are_reported_all_at_once(codecs: RealmCodecRegistry) -> None:
    """Every field that fails validation is named."""
    with pytest.raises(MultiInputValidationError) as err:
        codecs.get_decoder(ShelveBookArgs, CliRealm).decode(
            {"name": "", "genre": "fiction", "isbn": None, "pages": 1, "keywords": []}
        )

    assert set(err.value.errors) == {"name"}


def test_cli_args_must_have_every_field(codecs: RealmCodecRegistry) -> None:
    """A missing field is a decoding error."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(ShelveBookArgs, CliRealm).decode({"name": "Dune"})


def test_cli_update_actions_follow_the_flags(codecs: RealmCodecRegistry) -> None:
    """No value is no change, a value is a change, and --clear-x is a change to nothing."""
    decoder = codecs.get_decoder(RenameBookArgs, CliRealm)

    unchanged = decoder.decode({"ref_id": "3", "name": None, "isbn": None})
    changed = decoder.decode(
        {"ref_id": "3", "name": "Dune", "isbn": None, "clear_isbn": True}
    )

    assert unchanged.ref_id == EntityId("3")
    assert not unchanged.name.should_change
    assert not unchanged.isbn.should_change
    assert _changes_to(changed.name, BookName("Dune"))  # type: ignore[arg-type]
    assert _changes_to(changed.isbn, None)  # type: ignore[arg-type]


def test_web_update_actions_say_whether_to_change(codecs: RealmCodecRegistry) -> None:
    """The web sends each update as should_change and a value."""
    args = codecs.get_decoder(RenameBookArgs, WebRealm).decode(
        {
            "ref_id": "3",
            "name": {"should_change": True, "value": "Dune"},
            "isbn": {"should_change": True},
        }
    )

    assert _changes_to(args.name, BookName("Dune"))  # type: ignore[arg-type]
    # An optional with no value is cleared.
    assert _changes_to(args.isbn, None)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "name",
    [
        "Dune",
        {"value": "Dune"},
        {"should_change": True},
    ],
)
def test_web_update_actions_refuse_bad_shapes(
    codecs: RealmCodecRegistry, name: RealmThing
) -> None:
    """Not an object, no should_change, or a change of a required field to nothing."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(RenameBookArgs, WebRealm).decode(
            {"ref_id": "3", "name": name, "isbn": {"should_change": False}}
        )


def test_web_args_leave_a_missing_optional_as_none(codecs: RealmCodecRegistry) -> None:
    """The web may leave optional fields out."""
    args = codecs.get_decoder(ShelveBookArgs, WebRealm).decode(
        {"name": "Dune", "genre": "fiction", "pages": 1, "keywords": []}
    )

    assert args.isbn is None


def test_web_args_must_have_every_required_field(codecs: RealmCodecRegistry) -> None:
    """A missing required field is a decoding error."""
    with pytest.raises(RealmDecodingError):
        codecs.get_decoder(ShelveBookArgs, WebRealm).decode({"name": "Dune"})


def test_args_are_kept_in_the_event_store_with_their_updates(
    codecs: RealmCodecRegistry,
) -> None:
    """What a mutation was asked to do is recorded."""
    encoded = codecs.get_encoder(RenameBookArgs, EventStoreRealm).encode(
        RenameBookArgs(
            ref_id=EntityId("3"),
            name=UpdateAction.change_to(BookName("Dune")),
            isbn=UpdateAction.do_nothing(),
        )
    )

    assert encoded == {
        "ref_id": 3,
        "name": {"should_change": True, "value": "Dune"},
        "isbn": {"should_change": False},
    }


def test_a_result_goes_to_the_web(codecs: RealmCodecRegistry) -> None:
    """Results are encoded for the web, ids as text."""
    encoded = codecs.get_encoder(ShelveBookResult, WebRealm).encode(
        ShelveBookResult(ref_id=EntityId("3"), name=BookName("Dune"), isbn=None)
    )

    assert encoded == {"ref_id": "3", "name": "Dune", "isbn": None}


# The registry itself


def test_registered_types_are_found_by_base_type(codecs: RealmCodecRegistry) -> None:
    """The entities of the sample, and only those."""
    found = set(codecs.get_all_registered_types(Entity, DatabaseRealm))

    assert found == {Library, LibraryCard, Shelf, Book, Bookmark, Room, Display}
    assert BookName in set(codecs.get_all_registered_types(EntityName, DatabaseRealm))


def test_an_unknown_type_has_no_codecs(codecs: RealmCodecRegistry) -> None:
    """A class the registry never saw is not encoded by accident."""

    class _Stranger:
        pass

    with pytest.raises(EncoderNotFoundError):
        codecs.get_encoder(_Stranger, DatabaseRealm)  # type: ignore[type-var]
    with pytest.raises(DecoderNotFoundError):
        codecs.get_decoder(_Stranger, DatabaseRealm)  # type: ignore[type-var]
    with pytest.raises(EncoderNotFoundError):
        codecs.get_encoder(tuple[int, int], DatabaseRealm)  # type: ignore[type-var]
    with pytest.raises(DecoderNotFoundError):
        codecs.get_decoder(tuple[int, int], DatabaseRealm)  # type: ignore[type-var]


@pytest.mark.parametrize("ref", [ForwardRef("Book"), "Book"])
def test_names_of_types_resolve_only_to_the_root_type(
    codecs: RealmCodecRegistry, ref: ForwardRef | str
) -> None:
    """Recursive fields name their own type, and nothing else."""
    with pytest.raises(Exception, match="without a root type"):
        codecs.get_encoder(ref, DatabaseRealm)
    with pytest.raises(Exception, match="without a root type"):
        codecs.get_decoder(ref, DatabaseRealm)
    with pytest.raises(Exception, match="only allowed to be encoded as root types"):
        codecs.get_encoder(ref, DatabaseRealm, CatalogueEntry)
    with pytest.raises(Exception, match="only allowed to be encoded as root types"):
        codecs.get_decoder(ref, DatabaseRealm, CatalogueEntry)


def test_a_module_is_explored_once() -> None:
    """Exploring a module twice defines its codecs twice, which is refused."""
    with pytest.raises(Exception, match="Duplicate encoder"):
        ModuleExplorerRealmCodecRegistry.build_from_module_root(sample, sample)


def test_an_atomic_value_with_no_codecs_is_refused() -> None:
    """Every atomic value must say how it is stored."""

    @value
    class _Uncoded(AtomicValue[str]):
        the_value: str

    with pytest.raises(EncoderNotFoundError):
        ModuleExplorerRealmCodecRegistry.build_from_module_root(_module(_Uncoded))


def test_a_value_kept_out_of_the_database_has_no_database_codecs() -> None:
    """`only_in_realm` limits where a value goes."""

    @only_in_realm(WebRealm)
    @value
    class _WebOnly(CompositeValue):
        the_value: str

    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(_WebOnly)
    )

    assert registry.get_encoder(_WebOnly, WebRealm).encode(_WebOnly("x")) == {
        "the_value": "x"
    }
    with pytest.raises(EncoderNotFoundError):
        registry.get_encoder(_WebOnly, DatabaseRealm)


@value
class _Pages(AtomicValue[int]):
    """A page count, with the primitive codecs."""

    the_pages: int


class _PagesDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[_Pages]):
    """Pages to the database."""

    def to_primitive(self, value: _Pages) -> int:
        """The number."""
        return value.the_pages


class _PagesDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[_Pages]):
    """Pages from the database."""

    def from_raw_int(self, primitive: int) -> _Pages:
        """From the number."""
        return _Pages(primitive)


def test_primitive_atomic_value_codecs_take_their_type_from_the_class() -> None:
    """The helpers know what they wrap, and refuse other primitives."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(_Pages, _PagesDatabaseEncoder, _PagesDatabaseDecoder)
    )

    assert registry.db_encode(_Pages(3)) == 3
    assert registry.db_decode(_Pages, 3) == _Pages(3)
    with pytest.raises(RealmDecodingError):
        registry.db_decode(_Pages, "3")


@value
class _Flag(AtomicValue[bool]):
    """A yes or no."""

    the_flag: bool


@value
class _Weight(AtomicValue[float]):
    """A weight, in grams."""

    the_weight: float


@value
class _Label(AtomicValue[str]):
    """Some text."""

    the_label: str


@value
class _Day(AtomicValue[Date]):
    """A day."""

    the_day: Date


@value
class _Moment(AtomicValue[DateTime]):
    """A moment."""

    the_moment: DateTime


@value
class _Plain(AtomicValue[datetime]):
    """A moment of the standard library, which the helpers do not read."""

    the_moment: datetime


class _FlagDecoder(PrimitiveAtomicValueDatabaseDecoder[_Flag]):
    """Reads nothing: it overrides none of the conversions."""


class _WeightDecoder(PrimitiveAtomicValueDatabaseDecoder[_Weight]):
    """Reads nothing: it overrides none of the conversions."""


class _LabelDecoder(PrimitiveAtomicValueDatabaseDecoder[_Label]):
    """Reads nothing: it overrides none of the conversions."""


class _DayDecoder(PrimitiveAtomicValueDatabaseDecoder[_Day]):
    """Reads nothing: it overrides none of the conversions."""


class _MomentDecoder(PrimitiveAtomicValueDatabaseDecoder[_Moment]):
    """Reads nothing: it overrides none of the conversions."""


class _PlainDecoder(PrimitiveAtomicValueDatabaseDecoder[_Plain]):
    """Reads nothing: it overrides none of the conversions."""


class _NoPagesDecoder(PrimitiveAtomicValueDatabaseDecoder[_Pages]):
    """Reads nothing: it overrides none of the conversions."""


@pytest.mark.parametrize(
    ("decoder", "raw"),
    [
        (_FlagDecoder(), True),
        (_NoPagesDecoder(), 3),
        (_WeightDecoder(), 2.5),
        (_LabelDecoder(), "x"),
        (_DayDecoder(), Date(2026, 6, 15)),
        (_MomentDecoder(), DateTime(2026, 6, 15, 9, 0)),
        (_PlainDecoder(), datetime(2026, 6, 15, 9, 0, tzinfo=UTC)),
    ],
    ids=["bool", "int", "float", "str", "date", "datetime", "stdlib-datetime"],
)
def test_a_primitive_decoder_reads_only_the_conversion_it_overrides(
    decoder: PrimitiveAtomicValueDatabaseDecoder[AtomicValue[object]],  # type: ignore[type-var]
    raw: RealmThing,
) -> None:
    """Each primitive goes to its own conversion, which a decoder must give."""
    with pytest.raises(Exception, match="Off the beaten codepath"):
        decoder.decode(raw)


@value
class _Shelving(CompositeValue):
    """A value whose codecs need the registry to encode their parts."""

    isbn: Isbn


class _ShelvingDatabaseEncoder(RealmEncoder[_Shelving, DatabaseRealm]):
    """Encode with the registry, which is handed in when it is built."""

    _realm_codec_registry: RealmCodecRegistry = PROVIDE_VIA_REGISTRY

    def encode(self, value: _Shelving) -> RealmThing:
        """Encode the ISBN as the registry would, upper cased."""
        return str(self._realm_codec_registry.db_encode(value.isbn)).upper()


class _ShelvingDatabaseDecoder(RealmDecoder[_Shelving, DatabaseRealm]):
    """Decode with the registry, which is handed in when it is built."""

    _realm_codec_registry: RealmCodecRegistry = PROVIDE_VIA_REGISTRY

    def decode(self, value: RealmThing) -> _Shelving:
        """Decode the ISBN as the registry would."""
        return _Shelving(self._realm_codec_registry.db_decode(Isbn, value))


def test_explicit_codecs_get_the_registry_they_are_built_in() -> None:
    """Codecs that need others are given the registry, and win over the standard ones."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        sample,
        _module(_Shelving, _ShelvingDatabaseEncoder, _ShelvingDatabaseDecoder),
    )

    assert registry.db_encode(_Shelving(Isbn(_ISBN))) == _ISBN
    assert registry.db_decode(_Shelving, _ISBN) == _Shelving(Isbn(_ISBN))
    assert dataclasses.is_dataclass(_Shelving)


# The less common shapes of what the realms hand over


def test_web_update_actions_can_leave_a_field_alone(
    codecs: RealmCodecRegistry,
) -> None:
    """should_change false is no change, whatever else is there."""
    args = codecs.get_decoder(RenameBookArgs, WebRealm).decode(
        {
            "ref_id": "3",
            "name": {"should_change": False, "value": "ignored"},
            "isbn": {"should_change": False},
        }
    )

    assert not args.name.should_change
    assert not args.isbn.should_change


def test_web_args_say_which_field_fails_validation(
    codecs: RealmCodecRegistry,
) -> None:
    """A value its type refuses is an input validation error, by its field."""
    with pytest.raises(MultiInputValidationError) as raised:
        codecs.get_decoder(ShelveBookArgs, WebRealm).decode(
            {"name": "", "genre": "fiction", "pages": 1, "keywords": []}
        )

    assert set(raised.value.errors) == {"name"}


@pytest.mark.parametrize("realm", [CliRealm, WebRealm])
def test_args_must_be_an_object(
    codecs: RealmCodecRegistry, realm: type[CliRealm] | type[WebRealm]
) -> None:
    """Not a list, nor a plain value."""
    with pytest.raises(RealmDecodingError, match="dictonary object"):
        codecs.get_decoder(ShelveBookArgs, realm).decode(["Dune"])


def test_a_record_must_be_an_object(codecs: RealmCodecRegistry) -> None:
    """A row of a record is a mapping of its columns."""
    with pytest.raises(RealmDecodingError, match="dictonary object"):
        codecs.get_decoder(Review, DatabaseRealm).decode("a review")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('["a", "b"]', ["a", "b"]),
        ('"a"', ["a"]),
        ("not json", ["not json"]),
        ("a", ["a"]),
        (["a"], ["a"]),
        (7, [7]),
    ],
    ids=["json-list", "json-scalar", "not-json", "plain-text", "a-list", "a-number"],
)
def test_lists_and_sets_read_from_json_text_a_list_or_one_item(
    codecs: RealmCodecRegistry, raw: RealmThing, expected: list[object]
) -> None:
    """What a column or a form gives is made a list, and a set the same."""
    item_type = int if expected == [7] else str

    as_list = codecs.get_decoder(list[item_type], DatabaseRealm).decode(raw)  # type: ignore[valid-type]
    as_set = codecs.get_decoder(set[item_type], DatabaseRealm).decode(raw)  # type: ignore[valid-type]

    assert as_list == expected
    assert as_set == set(expected)


def test_a_dict_key_must_encode_to_text_or_a_number(
    codecs: RealmCodecRegistry,
) -> None:
    """JSON keys can be nothing else."""
    encoder = codecs.get_encoder(dict[Dimensions, int], DatabaseRealm)  # type: ignore[type-var]

    with pytest.raises(RealmDecodingError, match="to be a string"):
        encoder.encode({Dimensions(1, 2): 3})


def test_a_union_none_of_whose_types_encode_the_value_is_refused(
    codecs: RealmCodecRegistry,
) -> None:
    """Each type is tried in turn."""
    encoder = codecs.get_encoder(BookName | Isbn, DatabaseRealm)  # type: ignore[arg-type]

    with pytest.raises(RealmDecodingError, match="Could not encode value"):
        encoder.encode(Dimensions(1, 2))  # type: ignore[arg-type]


def test_a_union_without_none_needs_its_field(codecs: RealmCodecRegistry) -> None:
    """Only a union with None takes a missing field as None."""
    with_none = codecs.get_decoder(Isbn | None, DatabaseRealm)  # type: ignore[arg-type]
    without = codecs.get_decoder(BookName | Isbn, DatabaseRealm)  # type: ignore[arg-type]

    assert with_none.treat_missing_as_none
    assert not without.treat_missing_as_none


def test_floats_read_from_ints(codecs: RealmCodecRegistry) -> None:
    """A whole number from the database is a float all the same."""
    decoder = codecs.get_decoder(float, DatabaseRealm)

    assert decoder.decode(2.5) == 2.5
    assert decoder.decode(2) == 2.0
    assert isinstance(decoder.decode(2), float)


def test_a_composite_reads_from_a_mapping_and_from_bytes(
    codecs: RealmCodecRegistry,
) -> None:
    """Drivers give rows as mappings, and JSON as bytes."""
    decoder = codecs.get_decoder(Dimensions, DatabaseRealm)

    assert decoder.decode(
        types.MappingProxyType({"width_mm": 1, "height_mm": 2})  # type: ignore[arg-type]
    ) == Dimensions(1, 2)
    assert decoder.decode(b'{"width_mm": 1, "height_mm": 2}') == Dimensions(1, 2)  # type: ignore[arg-type]


# Exploring modules: what is skipped, what is refused


@only_in_realm(WebRealm)
@value
class _WebWord(AtomicValue[str]):
    """A word only the web sees."""

    the_word: str


@only_in_realm(WebRealm)
@value
class _WebNote(CompositeValue):
    """A note only the web sees."""

    the_note: str


@only_in_realm(WebRealm)
class _WebColour(EnumValue):
    """A colour only the web sees."""

    RED = "red"


@only_in_realm(WebRealm)
class _WebLibrary(Library):
    """A library only the web sees."""


@only_in_realm(WebRealm)
class _WebReview(Review):
    """A review only the web sees."""


@only_in_realm(WebRealm)
class _WebShelveBookArgs(ShelveBookArgs):
    """Args only the web gives."""


@only_in_realm(CliRealm)
class _CliShelveBookResult(ShelveBookResult):
    """A result only the command line shows."""


def test_things_kept_out_of_a_realm_get_no_codecs_for_it() -> None:
    """Nor does a value kept out of the database need its codecs."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(
            _WebWord,
            _WebColour,
            _WebLibrary,
            _WebReview,
            _WebShelveBookArgs,
            _CliShelveBookResult,
        )
    )

    for thing in [_WebWord, _WebColour, _WebLibrary, _WebReview]:
        with pytest.raises(EncoderNotFoundError):
            registry.get_encoder(thing, DatabaseRealm)  # type: ignore[type-var]
    with pytest.raises(DecoderNotFoundError):
        registry.get_decoder(_WebShelveBookArgs, CliRealm)
    with pytest.raises(EncoderNotFoundError):
        registry.get_encoder(_CliShelveBookResult, WebRealm)


def test_registered_types_are_found_only_in_their_realms(
    codecs: RealmCodecRegistry,
) -> None:
    """And by their decoders, for those that are only read in a realm."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(_WebWord, _WebNote)
    )

    in_the_database = set(registry.get_all_registered_types(Value, DatabaseRealm))
    on_the_web = set(registry.get_all_registered_types(Value, WebRealm))

    assert {_WebWord, _WebNote}.isdisjoint(in_the_database)
    assert _WebNote in on_the_web
    assert set(codecs.get_all_registered_types(UseCaseArgsBase, CliRealm)) == {
        RenameBookArgs,
        ShelveBookArgs,
    }


def test_an_atomic_value_needs_a_database_decoder_as_well() -> None:
    """Writing it is not enough."""
    with pytest.raises(DecoderNotFoundError, match="No decoder"):
        ModuleExplorerRealmCodecRegistry.build_from_module_root(
            _module(_Pages, _PagesDatabaseEncoder)
        )


def test_two_decoders_for_one_thing_in_one_realm_are_refused() -> None:
    """Which one would be used is not up to the order of a module."""
    with pytest.raises(Exception, match="Duplicate decoder"):
        ModuleExplorerRealmCodecRegistry.build_from_module_root(
            _module(
                _Pages,
                _PagesDatabaseEncoder,
                _PagesDatabaseDecoder,
                _another(_PagesDatabaseDecoder),
            )
        )


def _another(cls: type) -> type:
    """A subclass of the class, with nothing more to it."""
    return type(f"Another{cls.__name__}", (cls,), {"__module__": __name__})


_RealmT = TypeVar("_RealmT", bound=Realm)
_ConceptT = TypeVar("_ConceptT", bound=Concept)


class _MostlyIsbnEncoder(RealmEncoder[Isbn, _RealmT], Generic[_RealmT]):
    """Encodes an ISBN for whichever realm a subclass names."""

    def encode(self, value: Isbn) -> RealmThing:
        """The digits, with a mark."""
        return f"isbn:{value.the_isbn}"


class _MostlyIsbnDecoder(RealmDecoder[Isbn, _RealmT], Generic[_RealmT]):
    """Decodes an ISBN for whichever realm a subclass names."""

    def decode(self, value: RealmThing) -> Isbn:
        """The digits."""
        return Isbn(str(value))


class _CliIsbnEncoder(_MostlyIsbnEncoder[CliRealm]):
    """The realm is in this class, the concept in its base."""


class _ForDatabaseDecoder(RealmDecoder[_ConceptT, DatabaseRealm], Generic[_ConceptT]):
    """Decodes anything for the database, as a subclass says."""

    def decode(self, value: RealmThing) -> _ConceptT:
        """The value read as an ISBN."""
        return cast(_ConceptT, Isbn(str(value).removeprefix("isbn:")))


class _Mixin:
    """A plain base, which says nothing of concepts or realms."""


class _IsbnDatabaseDecoder(_Mixin, _ForDatabaseDecoder[Isbn]):
    """The concept is in this class, the realm in its base."""


def test_codecs_name_their_concept_and_realm_through_their_bases() -> None:
    """However deep in the bases each is."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(
            _MostlyIsbnEncoder,
            _CliIsbnEncoder,
            _ForDatabaseDecoder,
            _IsbnDatabaseDecoder,
        )
    )

    assert registry.get_encoder(Isbn, CliRealm).encode(Isbn(_ISBN)) == f"isbn:{_ISBN}"
    assert registry.get_decoder(Isbn, DatabaseRealm).decode(f"isbn:{_ISBN}") == Isbn(
        _ISBN
    )


@pytest.mark.parametrize(
    ("codec", "match"),
    [
        (
            type("_Vague", (RealmEncoder,), {"__module__": __name__}),
            "concept class from encoder",
        ),
        (
            type("_Vague", (RealmDecoder,), {"__module__": __name__}),
            "concept class from decoder",
        ),
        (
            type("_NoRealm", (_MostlyIsbnEncoder,), {"__module__": __name__}),
            "realm class from encoder",
        ),
        (
            type("_NoRealm", (_MostlyIsbnDecoder,), {"__module__": __name__}),
            "realm class from decoder",
        ),
    ],
    ids=[
        "encoder-of-nothing",
        "decoder-of-nothing",
        "encoder-of-no-realm",
        "decoder-of-no-realm",
    ],
)
def test_a_codec_that_names_no_concept_or_realm_is_refused(
    codec: type, match: str
) -> None:
    """The registry cannot tell what it is for."""
    module = types.ModuleType(f"realm_standard_test_{next(_module_names)}")
    codec.__module__ = module.__name__
    setattr(module, codec.__name__, codec)

    with pytest.raises(Exception, match=match):
        ModuleExplorerRealmCodecRegistry.build_from_module_root(module)


def test_codecs_imported_into_a_module_are_not_its_own() -> None:
    """Nor are the registry's own."""
    module = types.ModuleType(f"realm_standard_test_{next(_module_names)}")
    for codec in [
        IsbnDatabaseEncoder,
        IsbnDatabaseDecoder,
        _UpdateActionEventStoreEncoder,
        _UpdateActionWebDecoder,
    ]:
        setattr(module, codec.__name__, codec)

    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(module)

    with pytest.raises(EncoderNotFoundError):
        registry.get_encoder(Isbn, DatabaseRealm)
    with pytest.raises(DecoderNotFoundError):
        registry.get_decoder(Isbn, DatabaseRealm)


def test_a_name_of_the_root_type_finds_its_codecs(codecs: RealmCodecRegistry) -> None:
    """A recursive field is coded as its root."""
    encoder: RealmEncoder[Dimensions, DatabaseRealm] = codecs.get_encoder(
        ForwardRef("Dimensions"), DatabaseRealm, Dimensions
    )
    decoder: RealmDecoder[Dimensions, DatabaseRealm] = codecs.get_decoder(
        ForwardRef("Dimensions"), DatabaseRealm, Dimensions
    )

    decoded = decoder.decode(encoder.encode(Dimensions(1, 2)))

    assert decoded == Dimensions(1, 2)


def test_a_thing_with_no_decoder_in_any_realm_is_refused(
    codecs: RealmCodecRegistry,
) -> None:
    """Not even one for the database to fall back on."""

    @value
    class _Unseen(CompositeValue):
        the_value: str

    with pytest.raises(DecoderNotFoundError, match="Could not find decoder"):
        codecs.get_decoder(_Unseen, WebRealm)


def test_an_update_of_a_named_type_is_not_read_from_the_web(
    codecs: RealmCodecRegistry,
) -> None:
    """Only a real type can be changed to."""
    decoder = codecs.get_decoder(
        UpdateAction["Book"], WebRealm, Book  # type: ignore[type-var]
    )

    with pytest.raises(Exception, match="Off the beaten codepath"):
        decoder.decode({"should_change": True, "value": "x"})


@use_case_args
class _VirtualArgs(UseCaseArgsBase):
    """Args with a field only named, as `from __future__ import annotations` makes."""

    name: "BookName"


def test_args_with_a_field_only_named_are_not_read_from_the_web() -> None:
    """The registry cannot tell the field's type."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        _module(_VirtualArgs)
    )

    with pytest.raises(RealmDecodingError, match="virtual field"):
        registry.get_decoder(_VirtualArgs, WebRealm).decode({"name": "Dune"})


def test_a_primitive_decoder_of_no_known_primitive_is_refused() -> None:
    """Only the primitives the registry registers are read."""
    with pytest.raises(Exception, match="Off the beaten codepath"):
        _StandardPrimitiveDatabaseDecoder(complex).decode(1)  # type: ignore[type-var]


def test_a_codec_a_thing_defines_is_kept_over_the_standard_one(
    codecs: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The standard codec is added only for what has none."""
    encoder = codecs.get_encoder(Dimensions, WebRealm)
    decoder = codecs.get_decoder(Dimensions, WebRealm)

    codecs._add_encoder_unless_custom(
        Dimensions,
        WebRealm,
        _StandardCompositeValueEncoder(codecs, Dimensions, WebRealm),
    )
    codecs._add_decoder_unless_custom(
        Dimensions,
        WebRealm,
        _StandardCompositeValueDecoder(codecs, Dimensions, WebRealm),
    )

    assert codecs.get_encoder(Dimensions, WebRealm) is encoder
    assert codecs.get_decoder(Dimensions, WebRealm) is decoder
