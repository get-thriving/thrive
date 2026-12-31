"""Tests for a directory."""

import pytest
from jupiter.core.apps.docs.sub.dir.name import DirName
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _root() -> Dir:
    return Dir.new_root_dir(
        make_domain_context(), doc_collection_ref_id=EntityId("1"), name=DirName("Root")
    )


def _recipes() -> Dir:
    return Dir.new_dir(
        make_domain_context(),
        doc_collection_ref_id=EntityId("1"),
        parent_dir_ref_id=EntityId("2"),
        name=DirName("Recipes"),
    )


def test_the_root_directory_has_no_parent_and_stays() -> None:
    """It cannot be archived, removed or moved."""
    root = _root()

    assert root.is_root
    assert not root.is_safe_to_archive
    assert root.doc_collection.ref_id == EntityId("1")
    with pytest.raises(Exception, match="not set"):
        assert root.parent_dir_ref_id_sure
    with pytest.raises(InputValidationError, match="Cannot change the parent"):
        root.update(
            make_domain_context(),
            name=UpdateAction.do_nothing(),
            parent_dir_ref_id=UpdateAction.change_to(EntityId("3")),
        )


def test_a_directory_sits_in_another() -> None:
    """It nests under its parent, and can be archived."""
    recipes = _recipes()

    assert not recipes.is_root
    assert recipes.is_safe_to_archive
    assert recipes.parent_dir_ref_id_sure == EntityId("2")
    assert Dir.nested_under() == "parent_dir_ref_id"


def test_a_directory_is_renamed_and_moved() -> None:
    """Or kept as it was."""
    recipes = _recipes()

    moved = recipes.update(
        make_domain_context(),
        name=UpdateAction.change_to(DirName("Cooking")),
        parent_dir_ref_id=UpdateAction.change_to(EntityId("3")),
    )
    kept = recipes.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        parent_dir_ref_id=UpdateAction.do_nothing(),
    )

    assert (moved.name, moved.parent_dir_ref_id) == (DirName("Cooking"), EntityId("3"))
    assert (kept.name, kept.parent_dir_ref_id) == (DirName("Recipes"), EntityId("2"))
    renamed_root = _root().update(
        make_domain_context(),
        name=UpdateAction.change_to(DirName("Everything")),
        parent_dir_ref_id=UpdateAction.do_nothing(),
    )
    assert renamed_root.parent_dir_ref_id is None
