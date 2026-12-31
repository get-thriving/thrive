"""Tests for what a concept is."""

from jupiter.framework.concept import Concept
from jupiter.framework.entity import Entity
from jupiter.framework.record import Record
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.value import Value


def test_values_entities_and_records_are_all_concepts() -> None:
    """The things of a domain share the one base."""
    assert all(issubclass(kind, Concept) for kind in [Value, Entity, Record])


def test_a_domains_own_things_are_concepts() -> None:
    """Through the kinds they are."""
    assert issubclass(Book, Concept)
    assert isinstance(Isbn("9780441013593"), Concept)
