"""Tests for the realm codec registry built by exploring modules."""

import dataclasses
import json
import types
from datetime import date, datetime
from itertools import count
from typing import ForwardRef

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import NOT_USED_NAME, EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import Entity
from jupiter.framework.errors import MultiInputValidationError
from jupiter.framework.realm.realm import (
    PROVIDE_VIA_REGISTRY,
    CliRealm,
    DatabaseRealm,
    DecoderNotFoundError,
    EncoderNotFoundError,
    EventStoreRealm,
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
)
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.catalogue_entry import CatalogueEntry
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.display import Display
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample.library import Library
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
from jupiter.framework.value import AtomicValue, CompositeValue, value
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


@pytest.mark.parametrize(
    "raw", ["not json", "null", json.dumps([1, 2]), {"width_mm": 1}]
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

    assert found == {Library, Shelf, Book, Bookmark, Room, Display}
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
