"""Tests for whether an instance waits for its first user."""

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.admin.testing.fakes import FakeInvitesUow, ctx_on_day
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.hosting import Hosting
from jupiter.core.users.root import User
from jupiter.core.users.service.create_local_user import CreateLocalUserService
from jupiter.core.users.testing.builders import local_user


def _global_props(hosting: Hosting) -> Any:
    return SimpleNamespace(hosting=hosting)


def _needs(hosting: Hosting, users: list[User]) -> bool:
    service = CreateLocalUserService(
        SimpleNamespace(),  # type: ignore[arg-type]
        _global_props(hosting),
        SimpleNamespace(),  # type: ignore[arg-type]
    )
    return asyncio.run(service.needs_first_user(FakeInvitesUow(users, [])))  # type: ignore[arg-type]


# Whether an instance is waiting for the user that sets it up.
@pytest.mark.parametrize("hosting", [Hosting.SELF_HOSTED, Hosting.LOCAL])
def test_it_does_until_there_is_a_user(hosting: Hosting) -> None:
    """Self-hosted, and local in its stead, with nobody here yet."""
    assert _needs(hosting, [])
    assert not _needs(hosting, [local_user("1")])


def test_closed_accounts_count() -> None:
    """Closing the first account does not open the instance again."""
    closed = local_user("1").mark_archived(ctx_on_day(), JupiterArchivalReason.USER)

    assert not _needs(Hosting.SELF_HOSTED, [closed])


def test_hosted_never_does() -> None:
    """Anyone can sign up there."""
    assert not _needs(Hosting.HOSTED_GLOBAL, [])
