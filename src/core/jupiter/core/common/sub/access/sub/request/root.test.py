"""Tests for a request by a user for access to an entity."""

from types import SimpleNamespace

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.principal_type import PrincipalType
from jupiter.core.common.sub.access.sub.request.root import AccessRequest
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

# There is only the user kind of principal so far; stand in for a future one.
_A_GROUP = SimpleNamespace(value="group")
_TODO = EntityLink.std(NamedEntityTag.TODO_TASK.value, EntityId("4"))


def _a_request(
    level: AccessLevel = AccessLevel.READER,
    principal: PrincipalType = PrincipalType.USER,
) -> AccessRequest:
    return AccessRequest.new_access_request(
        make_domain_context(), EntityId("1"), _TODO, principal, EntityId("9"), level
    )


def test_a_new_request_is_requested() -> None:
    """By a user, for a level on an entity."""
    request = _a_request(AccessLevel.WRITER)

    assert request.access_domain.ref_id == EntityId("1")
    assert request.entity == _TODO
    assert request.user_ref_id == EntityId("9")
    assert request.access_level == AccessLevel.WRITER
    assert request.status == AccessRequestStatus.REQUESTED


def test_a_request_is_only_by_a_user() -> None:
    """Other principals are not supported yet."""
    with pytest.raises(InputValidationError, match="principal type"):
        _a_request(principal=_A_GROUP)  # type: ignore[arg-type]


def test_no_one_asks_to_own_an_entity() -> None:
    """Only to read, comment on or write it."""
    with pytest.raises(InputValidationError, match="reader, commenter, or writer"):
        _a_request(AccessLevel.OWNER)


def test_the_level_asked_for_changes() -> None:
    """Or stays as it is, but never to owner."""
    request = _a_request()
    ctx = make_domain_context()

    assert (
        request.change_access_level(
            ctx, UpdateAction.change_to(AccessLevel.COMMENTER)
        ).access_level
        == AccessLevel.COMMENTER
    )
    assert (
        request.change_access_level(ctx, UpdateAction.do_nothing()).access_level
        == AccessLevel.READER
    )
    with pytest.raises(InputValidationError, match="reader, commenter, or writer"):
        request.change_access_level(ctx, UpdateAction.change_to(AccessLevel.OWNER))


def test_a_requested_request_is_accepted_or_rejected() -> None:
    """Once."""
    request = _a_request()
    ctx = make_domain_context()

    assert request.mark_accepted(ctx).status == AccessRequestStatus.ACCEPTED
    assert request.mark_rejected(ctx).status == AccessRequestStatus.REJECTED


@pytest.mark.parametrize(
    "decided",
    [AccessRequestStatus.ACCEPTED, AccessRequestStatus.REJECTED],
)
def test_a_decided_request_is_not_decided_again(
    decided: AccessRequestStatus,
) -> None:
    """Until it is asked for again."""
    ctx = make_domain_context()
    request = _a_request()
    request = (
        request.mark_accepted(ctx)
        if decided == AccessRequestStatus.ACCEPTED
        else request.mark_rejected(ctx)
    )

    with pytest.raises(InputValidationError, match="Cannot accept"):
        request.mark_accepted(ctx)
    with pytest.raises(InputValidationError, match="Cannot reject"):
        request.mark_rejected(ctx)
    assert request.mark_requested(ctx).status == AccessRequestStatus.REQUESTED
