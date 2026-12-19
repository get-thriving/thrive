"""Tests for a grant of access to an entity, for a user."""

from types import SimpleNamespace

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.principal_type import PrincipalType
from jupiter.core.common.sub.access.sub.grant.root import AccessGrant
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import NOT_USED_NAME
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

# There is only the user kind of principal so far; stand in for a future one.
_A_GROUP = SimpleNamespace(value="group")
_TODO = EntityLink.std(NamedEntityTag.TODO_TASK.value, EntityId("4"))


def _a_grant(principal: PrincipalType = PrincipalType.USER) -> AccessGrant:
    return AccessGrant.new_access_grant(
        make_domain_context(),
        EntityId("1"),
        _TODO,
        principal,
        EntityId("9"),
        AccessLevel.READER,
    )


def test_a_new_grant_gives_a_user_a_level_on_an_entity() -> None:
    """In the access domain, with no name of its own."""
    grant = _a_grant()

    assert grant.access_domain.ref_id == EntityId("1")
    assert grant.entity == _TODO
    assert grant.principal == PrincipalType.USER
    assert grant.user_ref_id == EntityId("9")
    assert grant.access_level == AccessLevel.READER
    assert grant.name == NOT_USED_NAME


def test_a_grant_is_only_for_a_user() -> None:
    """Other principals are not supported yet."""
    with pytest.raises(InputValidationError, match="principal type"):
        _a_grant(principal=_A_GROUP)  # type: ignore[arg-type]


def test_the_level_of_a_grant_changes() -> None:
    """Or stays as it is."""
    grant = _a_grant()

    raised = grant.change_access_level(
        make_domain_context(), UpdateAction.change_to(AccessLevel.WRITER)
    )
    kept = grant.change_access_level(make_domain_context(), UpdateAction.do_nothing())

    assert raised.access_level == AccessLevel.WRITER
    assert kept.access_level == AccessLevel.READER
