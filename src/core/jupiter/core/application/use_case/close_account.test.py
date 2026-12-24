"""Tests for a user closing their own account."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from jupiter.core.application.use_case import close_account
from jupiter.core.application.use_case.close_account import (
    CloseAccountArgs,
    CloseAccountUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.hosting import Hosting
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_mutation_context
from jupiter.core.testing.world import World
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.core.users.testing.fakes import (
    RecordingCloseUserAccountService,
    fake_user_uow,
)
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _global_properties(hosting: Hosting) -> Any:
    return SimpleNamespace(hosting=hosting)


@pytest.fixture(autouse=True)
def _reset_close_service() -> None:
    RecordingCloseUserAccountService.reset()


def _close(user: User, users: list[User], hosting: Hosting) -> None:
    use_case = bare_use_case(
        CloseAccountUseCase,
        _ports=SimpleNamespace(),
        _global_properties=_global_properties(hosting),
    )
    with patch.object(
        close_account, "CloseUserAccountService", RecordingCloseUserAccountService
    ):
        asyncio.run(
            use_case._perform_transactional_mutation(
                fake_user_uow(users),
                SimpleNamespace(),
                make_mutation_context(user),
                CloseAccountArgs(),
            )
        )


def test_an_admin_cannot_close_their_account() -> None:
    """Whether or not there are other admins: they are neither removed nor demoted."""
    admin = local_user("1", UserRole.ADMIN)
    other = local_user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="admin cannot close"):
        _close(admin, [admin, other], Hosting.SELF_HOSTED)

    assert RecordingCloseUserAccountService.calls == []


def test_a_standard_user_can_close_their_account() -> None:
    """Closing is as before, for the user, with their own reason."""
    admin = local_user("1", UserRole.ADMIN)
    member = local_user("2", UserRole.STANDARD, "Bob")

    _close(member, [admin, member], Hosting.SELF_HOSTED)

    assert RecordingCloseUserAccountService.calls == [
        ("archive", (EntityId("2"), JupiterArchivalReason.USER))
    ]


def test_nothing_changes_on_hosted() -> None:
    """Roles grant nothing on hosted, so there is no admin to keep."""
    admin = local_user("1", UserRole.ADMIN)

    _close(admin, [admin], Hosting.HOSTED_GLOBAL)

    assert RecordingCloseUserAccountService.calls == [
        ("archive", (EntityId("1"), JupiterArchivalReason.USER))
    ]


async def test_closing_archives_the_user_and_their_workspace(world: World) -> None:
    """For real, with what comes after the commit."""
    member = await another_user(world)
    workspace_ref_id = await workspace_of(world, member)

    await world.execute(CloseAccountUseCase, CloseAccountArgs(), as_user=member)

    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(member, allow_archived=True)
        workspace = await uow.get_for(Workspace).load_by_id(
            workspace_ref_id, allow_archived=True
        )
    assert user.archived
    assert user.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
    assert workspace.archived
