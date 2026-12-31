"""Tests for the concept registry built by exploring modules."""

import types
from itertools import count

import pytest
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.concept import Concept
from jupiter.framework.concepts.registry import ConceptNotFoundError
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.entity import (
    BranchEntity,
    ContainsMany,
    ContainsOne,
    CrownEntity,
    IsRefId,
    LeafEntity,
    OwnsMany,
    ParentLink,
    RootEntity,
    StubEntity,
    entity,
)
from jupiter.framework.record import ContainsManyRecords, Record, record
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.library import Library

_module_names = count()


def _module(*classes: type) -> types.ModuleType:
    """A module that defines the given classes, as the registry sees it."""
    module = types.ModuleType(f"concepts_standard_test_{next(_module_names)}")
    for cls in classes:
        cls.__module__ = module.__name__
        setattr(module, cls.__name__, cls)
    return module


@entity
class _Root(RootEntity):
    """A root for the bad domains."""


@entity("_Root")
class _Leaf(LeafEntity):
    """A leaf under the root."""

    root: ParentLink


@entity("_Root")
class _Stub(StubEntity):
    """A stub under the root."""

    root: ParentLink


def test_the_sample_domain_is_a_good_one() -> None:
    """Its entities are found by name."""
    registry = ModuleExplorerConceptRegistry.build_from_module_root(sample)

    assert registry.get_entity_by_name("Book") is Book
    assert registry.get_entity_by_name("Library") is Library


def test_an_unknown_entity_is_not_found() -> None:
    """Values and records are concepts, but not entities."""
    registry = ModuleExplorerConceptRegistry.build_from_module_root(sample)

    for name in ["Nothing", "Isbn", "Review"]:
        with pytest.raises(ConceptNotFoundError):
            registry.get_entity_by_name(name)


def test_a_concept_name_is_used_once() -> None:
    """Two modules that define the same name are refused."""

    class Isbn(EntityName):
        """Another ISBN."""

    with pytest.raises(Exception, match="Duplicate concept name 'Isbn'"):
        ModuleExplorerConceptRegistry.build_from_module_root(sample, _module(Isbn))


def test_a_parent_must_be_registered() -> None:
    """An entity under a type no one defined is refused."""

    @entity("Nowhere")
    class _Orphan(LeafEntity):
        nowhere: ParentLink

    with pytest.raises(Exception, match="'Nowhere' which is not a registered"):
        ModuleExplorerConceptRegistry.build_from_module_root(_module(_Root, _Orphan))


def test_every_entity_must_reach_a_root() -> None:
    """Parents that go round in a circle never reach the top."""

    @entity("_LoopB")
    class _LoopA(BranchEntity):
        b: ParentLink

    @entity("_LoopA")
    class _LoopB(BranchEntity):
        a: ParentLink

    with pytest.raises(Exception, match="does not reach a root"):
        ModuleExplorerConceptRegistry.build_from_module_root(_module(_LoopA, _LoopB))


def test_a_records_parent_must_be_registered() -> None:
    """A record under a type no one defined is refused."""

    @record("Nowhere")
    class _Orphan(Record):
        nowhere: ParentLink

    with pytest.raises(Exception, match="'Nowhere' which is not a registered"):
        ModuleExplorerConceptRegistry.build_from_module_root(_module(_Root, _Orphan))


def test_every_record_must_reach_a_root() -> None:
    """Records whose parents go round in a circle are refused."""

    @record("_RecordB")
    class _RecordA(Record):
        b: ParentLink

    @record("_RecordA")
    class _RecordB(Record):
        a: ParentLink

    with pytest.raises(Exception, match="does not reach a root"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_RecordA, _RecordB)
        )


def test_a_link_must_point_at_a_registered_entity() -> None:
    """A link to an entity the registry does not know is refused."""

    @entity
    class _Lonely(RootEntity):
        books = ContainsMany(Book, shelf_ref_id=IsRefId())

    with pytest.raises(Exception, match="targeting 'Book' which is not a registered"):
        ModuleExplorerConceptRegistry.build_from_module_root(_module(_Lonely))


def test_a_root_can_hold_only_one_stub() -> None:
    """Stubs are singletons."""

    @entity
    class _ManyStubs(RootEntity):
        stubs = ContainsMany(_Stub, root_ref_id=IsRefId())

    with pytest.raises(Exception, match=r"\(Root\) cannot contain '_Stub' \(Stub\)"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _Stub, _ManyStubs)
        )


def test_a_root_can_hold_one_stub() -> None:
    """One is fine."""

    @entity
    class _OneStub(RootEntity):
        stub = ContainsOne(_Stub, root_ref_id=IsRefId())

    ModuleExplorerConceptRegistry.build_from_module_root(
        _module(_Root, _Stub, _OneStub)
    )


def test_a_leaf_cannot_contain_a_branch() -> None:
    """Leaves are at the bottom of the tree."""

    @entity("_Root")
    class _Branch(BranchEntity):
        root: ParentLink

    @entity("_Root")
    class _TopHeavy(LeafEntity):
        root: ParentLink
        branches = ContainsMany(_Branch, root_ref_id=IsRefId())

    with pytest.raises(Exception, match=r"\(Leaf\) cannot contain '_Branch'"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _Branch, _TopHeavy)
        )


def test_only_some_entities_hold_records() -> None:
    """A stub has no records."""

    @record("_RecordingStub")
    class _Note(Record):
        stub: ParentLink

    @entity("_Root")
    class _RecordingStub(StubEntity):
        root: ParentLink
        notes = ContainsManyRecords(_Note, stub_ref_id=IsRefId())

    with pytest.raises(Exception, match="only Root/Trunk/Branch/Leaf"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _Note, _RecordingStub)
        )


def test_an_entity_contains_only_the_records_it_is_the_parent_of() -> None:
    """They would be looked for by its id as their parent."""

    @record("_Root")
    class _Mark(Record):
        root: ParentLink

    @entity("_Root")
    class _MarkedLeaf(LeafEntity):
        root: ParentLink
        marks = ContainsManyRecords(_Mark, root_ref_id=IsRefId())

    with pytest.raises(Exception, match="the record's parent is '_Root'"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _Mark, _MarkedLeaf)
        )


def test_contains_cannot_go_round_in_a_circle() -> None:
    """Two leaves that contain each other are refused."""

    @entity("_Root")
    class _LeafA(LeafEntity):
        root: ParentLink

    @entity("_Root")
    class _LeafB(LeafEntity):
        root: ParentLink
        others = ContainsMany(_LeafA, root_ref_id=IsRefId())

    _LeafA.others = ContainsMany(_LeafB, root_ref_id=IsRefId())  # type: ignore[attr-defined]

    with pytest.raises(Exception, match="Cycle detected in Contains"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _LeafA, _LeafB)
        )


def test_owns_cannot_go_round_in_a_circle() -> None:
    """Two entities that own each other are refused."""

    @entity("_Root")
    class _OwnerA(LeafEntity):
        root: ParentLink

    @entity("_Root")
    class _OwnerB(LeafEntity):
        root: ParentLink
        owned = OwnsMany(_OwnerA, root_ref_id=IsRefId())

    _OwnerA.owned = OwnsMany(_OwnerB, root_ref_id=IsRefId())  # type: ignore[attr-defined]

    with pytest.raises(Exception, match="Cycle detected in Owns"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _OwnerA, _OwnerB)
        )


def test_imports_are_not_definitions() -> None:
    """A module that imports a concept does not define it a second time."""
    importer = types.ModuleType("concepts_standard_test_importer")
    importer.Book = Book  # type: ignore[attr-defined]

    registry = ModuleExplorerConceptRegistry.build_from_module_root(sample, importer)

    assert registry.get_entity_by_name("Book") is Book


def test_the_leaf_under_the_root_is_fine() -> None:
    """The helpers of these tests make a good domain on their own."""
    ModuleExplorerConceptRegistry.build_from_module_root(_module(_Root, _Leaf))


def test_an_entity_of_no_known_kind_contains_nothing() -> None:
    """A crown that is no branch nor leaf has no place in the tree."""

    @entity("_Root")
    class _Odd(CrownEntity):
        root: ParentLink
        leaves = ContainsMany(_Leaf, root_ref_id=IsRefId())

    with pytest.raises(Exception, match=r"\(Unknown\) cannot contain '_Leaf'"):
        ModuleExplorerConceptRegistry.build_from_module_root(
            _module(_Root, _Leaf, _Odd)
        )


def test_a_concept_of_no_known_kind_is_only_a_concept() -> None:
    """It is found by name, but is no entity, record or value."""

    class _Bare(Concept):
        pass

    registry = ModuleExplorerConceptRegistry.build_from_module_root(
        _module(_Root, _Leaf, _Bare)
    )

    assert registry._concepts["_Bare"] is _Bare
    assert "_Bare" not in registry._entities
    assert "_Bare" not in registry._records
    assert "_Bare" not in registry._values
