"""Tests for compiling entity link filters into SQL."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import NO_FILTER, EntityLinkFiltersCompiled
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.postgres.filters import compile_query_relative_to
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample_world import sample_metadata
from sqlalchemy import Select, Table, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Compiled


@pytest.fixture(scope="module")
def codecs() -> ModuleExplorerRealmCodecRegistry:
    """The codecs of the sample domain."""
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(sample)


@pytest.fixture(scope="module")
def book() -> Table:
    """The table of the books."""
    return sample_metadata("postgres").tables["book"]


def _compile(
    codecs: ModuleExplorerRealmCodecRegistry,
    book: Table,
    filters: EntityLinkFiltersCompiled,
    literal: bool,
) -> Compiled:
    query: Select[tuple[Primitive, ...]] = select(book)
    dialect = postgresql.dialect()  # type: ignore[no-untyped-call]
    return compile_query_relative_to(codecs, query, book, filters).compile(
        dialect=dialect, compile_kwargs={"literal_binds": literal}
    )


def _where(
    codecs: ModuleExplorerRealmCodecRegistry,
    book: Table,
    filters: EntityLinkFiltersCompiled,
) -> str:
    """The WHERE clause of a query on the books, as Postgres gets it."""
    text = str(_compile(codecs, book, filters, literal=True))
    return text.split("WHERE", 1)[1].strip() if "WHERE" in text else ""


def test_no_filters_leave_the_query_alone(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """Nor does a filter that says there is none."""
    assert _where(codecs, book, {}) == ""
    assert _where(codecs, book, {"name": NO_FILTER}) == ""


def test_primitives_are_compared_as_they_are(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """Numbers and strings go into the query unchanged."""
    assert _where(codecs, book, {"pages": 412}) == "book.pages = 412"
    assert _where(codecs, book, {"name": "Dune"}) == "book.name = 'Dune'"


def test_values_and_enums_are_encoded_for_the_database(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """With the codecs of the realm."""
    assert (
        _where(codecs, book, {"isbn": Isbn("9780441013593")})
        == "book.isbn = '9780441013593'"
    )
    assert _where(codecs, book, {"genre": Genre.HISTORY}) == "book.genre = 'history'"


def test_ids_are_compared_as_numbers(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """An entity id is an atomic value stored as an integer."""
    assert _where(codecs, book, {"shelf_ref_id": EntityId("3")}) == (
        "book.shelf_ref_id = 3"
    )


def test_a_composite_value_is_compared_whole(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """As the one column it is stored in, JSONB to JSONB."""
    compiled = _compile(
        codecs,
        book,
        {"dimensions": Dimensions(width_mm=108, height_mm=174)},
        literal=False,
    )

    assert str(compiled).endswith("WHERE book.dimensions = %(dimensions_1)s::JSONB")
    assert compiled.params == {"dimensions_1": {"width_mm": 108, "height_mm": 174}}


def test_a_list_is_any_of_its_items(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """And an empty list matches nothing."""
    assert (
        _where(codecs, book, {"ref_id": [EntityId("1"), EntityId("2")]})
        == "book.ref_id IN (1, 2)"
    )
    assert _where(codecs, book, {"ref_id": []}) == "false"


def test_filters_add_up(codecs: ModuleExplorerRealmCodecRegistry, book: Table) -> None:
    """Every filter must hold."""
    assert (
        _where(codecs, book, {"pages": 412, "genre": Genre.FICTION})
        == "book.pages = 412 AND book.genre = 'fiction'"
    )


def test_a_filter_of_another_kind_is_refused(
    codecs: ModuleExplorerRealmCodecRegistry, book: Table
) -> None:
    """Only what the filters can hold is compiled."""
    with pytest.raises(Exception, match="Invalid type of filter"):
        _where(codecs, book, {"pages": object()})  # type: ignore[dict-item]
