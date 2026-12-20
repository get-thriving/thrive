"""Tests for the working memory entry."""

from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_new_working_mem_belongs_to_its_collection() -> None:
    """And is live."""
    working_mem = WorkingMem.new_working_mem(make_domain_context(), EntityId("4"))

    assert working_mem.working_mem_collection.ref_id == EntityId("4")
    assert not working_mem.archived


def test_an_archived_working_mem_can_be_brought_back() -> None:
    """Nothing of its archiving is left."""
    ctx = make_domain_context()
    archived = WorkingMem.new_working_mem(ctx, EntityId("4")).mark_archived(
        ctx, JupiterArchivalReason.USER
    )

    back = archived.unarchive(ctx)

    assert archived.archived
    assert not back.archived
    assert back.archived_time is None
    assert back.archival_reason is None
