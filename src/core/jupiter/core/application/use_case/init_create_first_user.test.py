"""Tests for creating the first user of an instance."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from jupiter.core.admin.testing.fakes import (
    FakeInvitesUow,
    RecordingCreateLocalUserService,
    ctx_on_day,
    guest_use_case,
)
from jupiter.core.application.use_case import init_create_first_user
from jupiter.core.application.use_case.init_create_first_user import (
    InitCreateFirstUserArgs,
    InitCreateFirstUserUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.errors import InputValidationError


@pytest.fixture(autouse=True)
def _reset_service() -> None:
    RecordingCreateLocalUserService.reset()


def _create_first_user(uow: FakeInvitesUow) -> Any:
    use_case = guest_use_case(InitCreateFirstUserUseCase, uow)
    context = SimpleNamespace(domain_context=ctx_on_day())
    args = InitCreateFirstUserArgs(
        user_email_address=EmailAddress("ada@example.com"),
        user_name=UserName("Ada"),
        auth_password=SimpleNamespace(),  # type: ignore[arg-type]
        auth_password_repeat=SimpleNamespace(),  # type: ignore[arg-type]
    )
    with patch.object(
        init_create_first_user,
        "CreateLocalUserService",
        RecordingCreateLocalUserService,
    ):
        return asyncio.run(use_case._execute(SimpleNamespace(), context, args))


# Creating the first user of an instance.
def test_the_first_user_is_the_admin() -> None:
    """Nobody here yet, so this one is the admin."""
    _create_first_user(FakeInvitesUow([], []))

    assert RecordingCreateLocalUserService.created == [
        (UserRole.ADMIN, EmailAddress("ada@example.com"))
    ]


def test_it_is_closed_once_there_is_a_user() -> None:
    """After that, it is invites."""
    closed = local_user("1").mark_archived(ctx_on_day(), JupiterArchivalReason.USER)

    with pytest.raises(InputValidationError, match="first user"):
        _create_first_user(FakeInvitesUow([closed], []))

    assert RecordingCreateLocalUserService.created == []
