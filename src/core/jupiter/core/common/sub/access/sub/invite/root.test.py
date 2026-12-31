"""Tests for an invite that tells a user about a grant made for them."""

from jupiter.core.common.sub.access.sub.invite.root import AccessInvite
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import NOT_USED_NAME


def test_a_new_invite_points_at_its_grant() -> None:
    """In the access domain, with no name of its own."""
    access_invite = AccessInvite.new_access_invite(
        make_domain_context(), EntityId("1"), EntityId("5")
    )

    assert access_invite.access_domain.ref_id == EntityId("1")
    assert access_invite.access_grant_ref_id == EntityId("5")
    assert access_invite.name == NOT_USED_NAME
    assert not access_invite.archived
