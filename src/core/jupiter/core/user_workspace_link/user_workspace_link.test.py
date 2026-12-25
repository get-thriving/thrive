"""Tests for the link between a user and their workspace."""

from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_new_link_names_both_sides() -> None:
    """It ties the user to the workspace, from the time it is made."""
    link = UserWorkspaceLink.new_user_workspace_link(
        make_domain_context(),
        user_ref_id=EntityId("3"),
        workspace_ref_id=EntityId("4"),
    )

    assert link.user_ref_id == EntityId("3")
    assert link.workspace_ref_id == EntityId("4")
    assert link.created_time == DEFAULT_TEST_TIME
    assert not link.archived
