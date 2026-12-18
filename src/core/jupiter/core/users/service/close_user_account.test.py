"""Tests for what closing an account cleans up after its commit."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.users.service import close_user_account
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId


class _Repo:
    def __init__(self, entities: list[Any]) -> None:
        self._entities = entities

    async def find_all(self, allow_archived: bool = False) -> list[Any]:
        assert allow_archived
        return self._entities


class _Uow:
    def __init__(self, users: list[User], links: list[UserWorkspaceLink]) -> None:
        self._repos = {User: _Repo(users), UserWorkspaceLink: _Repo(links)}

    async def __aenter__(self) -> "_Uow":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    def get_for(self, entity_type: type) -> _Repo:
        return self._repos[entity_type]


class _Nothing:
    """Stands in for the services that clean up after the commit but aren't tested here."""

    def __init__(self, *args: Any) -> None:
        pass

    async def do_it(self, *args: Any) -> None:
        return None


def _clean_up(cancel_service: type) -> None:
    ports = SimpleNamespace(
        domain_storage_engine=SimpleNamespace(
            get_unit_of_work=lambda: _Uow([], []),
        ),
        apple_oauth_client=None,
        image_store=None,
        stripe_client=object(),
    )
    with (
        patch.object(close_user_account, "UrgentClearAuthInfoForUser", _Nothing),
        patch.object(close_user_account, "RemoveOwnerImageObjectsService", _Nothing),
        patch.object(
            close_user_account, "CancelUserSubscriptionsService", cancel_service
        ),
    ):
        asyncio.run(
            CloseUserAccountService(ports).clean_up_after_commit(  # type: ignore[arg-type]
                make_domain_context(), local_user("1"), EntityId("2")
            )
        )


# Closing an account cancels what the user pays for, whatever Stripe says.
def test_the_subscriptions_of_the_user_are_canceled() -> None:
    canceled_for: list[EntityId] = []

    class _Cancel(_Nothing):
        async def do_it(self, user_ref_id: EntityId) -> int:  # type: ignore[override]
            canceled_for.append(user_ref_id)
            return 1

    _clean_up(_Cancel)

    assert canceled_for == [EntityId("1")]


def test_stripe_failing_does_not_fail_the_closing() -> None:
    """The account is closed either way, and the daily clean-up tries again."""

    class _Failing(_Nothing):
        async def do_it(self, user_ref_id: EntityId) -> int:  # type: ignore[override]
            raise RuntimeError("Stripe is down")

    _clean_up(_Failing)
