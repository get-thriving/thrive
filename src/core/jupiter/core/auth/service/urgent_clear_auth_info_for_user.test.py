"""Tests for revoking the Apple token of a user whose account closes."""

import asyncio
from types import SimpleNamespace
from typing import Any

from jupiter.core.auth.service.urgent_clear_auth_info_for_user import (
    UrgentClearAuthInfoForUser,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId

# What the Apple doubles hold before the revoke, and what stands in for it after.
_STORED = "stored-by-the-test"
_CLEARED = "cleared-by-the-test"


class _Apple:
    def __init__(self, fails: bool) -> None:
        self.fails = fails
        self.revoked: list[str] = []

    async def revoke_refresh_token(self, token: str) -> None:
        if self.fails:
            raise RuntimeError("apple is down")
        self.revoked.append(token)

    def cleared_refresh_token(self) -> str:
        return _CLEARED


class _AuthApple:
    def __init__(self) -> None:
        self.refresh_token = _STORED
        self.refresh_token_expired = False

    def revoke_refresh_token(self, ctx: Any, cleared: str) -> "_AuthApple":
        revoked = _AuthApple()
        revoked.refresh_token = cleared
        revoked.refresh_token_expired = True
        return revoked


class _AuthAppleRepo:
    def __init__(self, auth_apple: _AuthApple) -> None:
        self.auth_apple = auth_apple

    async def load_by_parent(self, parent_ref_id: EntityId) -> _AuthApple:
        return self.auth_apple

    async def save(self, auth_apple: _AuthApple) -> None:
        self.auth_apple = auth_apple


def _revoke(apple: _Apple) -> _AuthApple:
    repo = _AuthAppleRepo(_AuthApple())
    uow = SimpleNamespace(get_for=lambda _entity: repo)
    asyncio.run(
        UrgentClearAuthInfoForUser(apple).revoke_apple_refresh_token(  # type: ignore[arg-type]
            uow,  # type: ignore[arg-type]
            make_domain_context(),
            local_user("1"),
        )
    )
    return repo.auth_apple


# The Apple token is only dropped once Apple has revoked it.
def test_accepted_revoke_clears_the_token() -> None:
    """Apple took it, so ours goes."""
    apple = _Apple(fails=False)

    auth_apple = _revoke(apple)

    assert apple.revoked == [_STORED]
    assert auth_apple.refresh_token == _CLEARED
    assert auth_apple.refresh_token_expired


def test_failed_revoke_keeps_the_token_to_try_again() -> None:
    """Apple didn't, so the cron has something to retry with."""
    auth_apple = _revoke(_Apple(fails=True))

    assert auth_apple.refresh_token == _STORED
    assert not auth_apple.refresh_token_expired
