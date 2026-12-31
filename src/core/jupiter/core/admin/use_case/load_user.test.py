"""Tests for the admin's view of one user."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from jupiter.core.admin.use_case import load_user
from jupiter.core.admin.use_case.load_user import (
    AdminLoadUserArgs,
    AdminLoadUserUseCase,
)
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.core.users.testing.fakes import FakeUserRepository, fake_user_uow
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


def test_load_user_of_an_archived_user_is_not_found() -> None:
    """An archived user is not found, like one that never was."""
    admin = local_user("1", UserRole.ADMIN)
    gone = local_user("2", UserRole.STANDARD, "Gone")
    use_case = bare_use_case(AdminLoadUserUseCase)

    with pytest.raises(EntityNotFoundError):
        asyncio.run(
            use_case._perform_transactional_read(
                fake_user_uow([admin, gone], archived={"2"}),
                make_readonly_context(admin),
                AdminLoadUserArgs(ref_id=EntityId("2")),
            )
        )


def test_load_user_gives_the_details_for_the_admin() -> None:
    """The details are the summary, the auth methods and the workspace name."""
    admin = local_user("1", UserRole.ADMIN)
    member = local_user("2", UserRole.STANDARD, "Bob")
    users = FakeUserRepository([admin, member])
    workspace = SimpleNamespace(name="Bob's life")

    class _Links:
        async def load_by_user(self, user_ref_id: EntityId) -> Any:
            return SimpleNamespace(workspace_ref_id=EntityId("900"))

    class _Workspaces:
        async def load_by_id(
            self, ref_id: EntityId, allow_archived: bool = False
        ) -> Any:
            assert ref_id == EntityId("900")
            return workspace

    class _Linked:
        async def do_it(self, uow: Any, user_ref_id: EntityId) -> list[UserAuthMethod]:
            return [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE]

    uow = SimpleNamespace(
        get_for=lambda entity: users if entity is User else _Workspaces(),
        get=lambda _repo: _Links(),
    )
    use_case = bare_use_case(AdminLoadUserUseCase)

    with patch.object(load_user, "LoadLinkedAuthMethodsService", _Linked):
        result = asyncio.run(
            use_case._perform_transactional_read(
                uow,
                make_readonly_context(admin),
                AdminLoadUserArgs(ref_id=EntityId("2")),
            )
        )

    assert result.user.summary.ref_id == EntityId("2")
    assert result.user.summary.role == UserRole.STANDARD
    assert result.user.linked_auth_methods == [
        UserAuthMethod.LOCAL,
        UserAuthMethod.GOOGLE,
    ]
    assert result.user.workspace_name == "Bob's life"
    assert result.user.verified is True
