"""Tests for an admin making another user an admin."""

import asyncio
from types import SimpleNamespace

import pytest
from jupiter.core.admin.use_case.promote_to_admin import (
    PromoteToAdminArgs,
    PromoteToAdminUseCase,
)
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_mutation_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.core.users.testing.fakes import FakeUserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


def _promote(admin: User, target_ref_id: str, users: list[User]) -> FakeUserRepository:
    repo = FakeUserRepository(users)
    uow = SimpleNamespace(get_for=lambda _entity: repo)
    use_case = bare_use_case(PromoteToAdminUseCase, _ports=SimpleNamespace())
    asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            make_mutation_context(admin),
            PromoteToAdminArgs(ref_id=EntityId(target_ref_id)),
        )
    )
    return repo


def test_promote_makes_a_standard_user_an_admin() -> None:
    """The user comes back saved with the admin role, and nobody else changes."""
    admin = local_user("1", UserRole.ADMIN)
    member = local_user("2", UserRole.STANDARD, "Bob")

    repo = _promote(admin, "2", [admin, member])

    assert [(u.ref_id, u.role) for u in repo.saved] == [(EntityId("2"), UserRole.ADMIN)]


def test_promote_refuses_an_admin() -> None:
    """There is nothing to do for someone who is one already."""
    admin = local_user("1", UserRole.ADMIN)
    other = local_user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="already an admin"):
        _promote(admin, "2", [admin, other])


def test_promote_of_an_archived_user_is_not_found() -> None:
    """A removed user is not found, so cannot be made an admin."""
    admin = local_user("1", UserRole.ADMIN)
    gone = local_user("2", UserRole.STANDARD, "Gone")
    repo = FakeUserRepository([admin, gone], archived={"2"})
    uow = SimpleNamespace(get_for=lambda _entity: repo)
    use_case = bare_use_case(PromoteToAdminUseCase, _ports=SimpleNamespace())

    with pytest.raises(EntityNotFoundError):
        asyncio.run(
            use_case._perform_transactional_mutation(
                uow,
                SimpleNamespace(),
                make_mutation_context(admin),
                PromoteToAdminArgs(ref_id=EntityId("2")),
            )
        )

    assert repo.saved == []
