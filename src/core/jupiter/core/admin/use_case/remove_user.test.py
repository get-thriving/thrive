"""Tests for an admin removing a user."""

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from jupiter.core.admin.use_case import remove_user
from jupiter.core.admin.use_case.remove_user import (
    AdminRemoveUserArgs,
    AdminRemoveUserUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_mutation_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.core.users.testing.fakes import (
    RecordingCloseUserAccountService,
    fake_user_uow,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


@pytest.fixture(autouse=True)
def _reset_close_service() -> None:
    RecordingCloseUserAccountService.reset()


def _remove(admin: User, target_ref_id: str, users: list[User]) -> None:
    use_case = bare_use_case(AdminRemoveUserUseCase, _ports=SimpleNamespace())
    with patch.object(
        remove_user, "CloseUserAccountService", RecordingCloseUserAccountService
    ):
        asyncio.run(
            use_case._perform_transactional_mutation(
                fake_user_uow(users),
                SimpleNamespace(),
                make_mutation_context(admin),
                AdminRemoveUserArgs(ref_id=EntityId(target_ref_id)),
            )
        )


def test_remove_user_closes_the_account_for_the_admin_reason() -> None:
    """A standard user is closed with the admin as the reason."""
    admin = local_user("1", UserRole.ADMIN)
    member = local_user("2", UserRole.STANDARD, "Bob")

    _remove(admin, "2", [admin, member])

    assert RecordingCloseUserAccountService.calls == [
        ("archive", (EntityId("2"), JupiterArchivalReason.ADMIN))
    ]


def test_remove_user_refuses_the_admin_themselves() -> None:
    """An admin closes their own account the usual way."""
    admin = local_user("1", UserRole.ADMIN)

    with pytest.raises(InputValidationError, match="yourself"):
        _remove(admin, "1", [admin])

    assert RecordingCloseUserAccountService.calls == []


def test_remove_user_refuses_another_admin() -> None:
    """Another admin cannot be removed."""
    admin = local_user("1", UserRole.ADMIN)
    other = local_user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="admin"):
        _remove(admin, "2", [admin, other])

    assert RecordingCloseUserAccountService.calls == []
