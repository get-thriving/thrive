"""Tests for a doc."""

from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _pancakes() -> Doc:
    return Doc.new_doc(
        make_domain_context(),
        doc_collection_ref_id=EntityId("1"),
        parent_dir_ref_id=EntityId("2"),
        idempotency_key=DocIdempotencyKey("pancakes-1"),
        name=DocName("Pancakes"),
    )


def test_a_doc_sits_in_a_directory() -> None:
    """Of a doc collection, with the key it was made with."""
    doc = _pancakes()

    assert doc.doc_collection.ref_id == EntityId("1")
    assert doc.parent_dir_ref_id == EntityId("2")
    assert doc.idempotency_key == DocIdempotencyKey("pancakes-1")
    assert doc.name == DocName("Pancakes")


def test_a_doc_is_renamed_and_moved() -> None:
    """Or kept as it was."""
    doc = _pancakes()

    moved = doc.update(
        make_domain_context(),
        name=UpdateAction.change_to(DocName("Crepes")),
        parent_dir_ref_id=UpdateAction.change_to(EntityId("3")),
    )
    kept = doc.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        parent_dir_ref_id=UpdateAction.do_nothing(),
    )

    assert (moved.name, moved.parent_dir_ref_id) == (DocName("Crepes"), EntityId("3"))
    assert (kept.name, kept.parent_dir_ref_id) == (DocName("Pancakes"), EntityId("2"))
