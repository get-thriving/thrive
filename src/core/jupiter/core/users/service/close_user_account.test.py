"""Tests for what closing an account cleans up after its commit."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.commerce.service.cancel_user_subscriptions import (
    CancelUserSubscriptionsService,
)
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.common.sub.images.service.remove_owner_image_objects import (
    RemoveOwnerImageObjectsService,
)
from jupiter.core.notifications.testing.builders import settings_of, turn_on
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLink,
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User
from jupiter.core.users.service import close_user_account
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.testing.builders import register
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


async def test_closing_twice_leaves_the_link_archived_once(world: World) -> None:
    """An archived link is kept as it is."""
    member = await another_user(world)
    service = CloseUserAccountService(world.ports)

    for _ in range(2):
        async with world.uow() as uow:
            user = await uow.get_for(User).load_by_id(member, allow_archived=True)
            await service.archive_in_transaction(
                world.domain_context(), uow, user, JupiterArchivalReason.USER
            )

    async with world.uow() as uow:
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(member)
    assert link.archived


async def test_the_image_store_failing_does_not_fail_the_closing(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The account is closed either way."""
    member = await another_user(world)
    canceled: list[EntityId] = []

    async def failing(*args: object) -> None:
        raise RuntimeError("The store is down")

    async def cancel(self: object, user_ref_id: EntityId) -> int:
        canceled.append(user_ref_id)
        return 0

    monkeypatch.setattr(RemoveOwnerImageObjectsService, "do_it", failing)
    monkeypatch.setattr(CancelUserSubscriptionsService, "do_it", cancel)
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(member)

    await CloseUserAccountService(world.ports).clean_up_after_commit(
        world.domain_context(), user, await workspace_of(world, member)
    )

    assert canceled == [member]


async def test_the_devices_of_the_user_go_with_the_account(world: World) -> None:
    """They are not kept with the archived rows, and nobody else's are touched."""
    member = await another_user(world)
    await register(world, as_user=member)
    adas = await register(world)

    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(member)
        await CloseUserAccountService(world.ports).archive_in_transaction(
            world.domain_context(), uow, user, JupiterArchivalReason.USER
        )

    async with world.uow() as uow:
        assert await uow.get_for(Device).find_all(member, allow_archived=True) == []
        assert await uow.get_for(Device).find_all(world.user_ref_id) == [adas]


async def test_the_notifications_of_the_user_go_with_the_devices(world: World) -> None:
    """Nobody is nudged about an account that is closed."""
    member = await another_user(world)
    device = await turn_on(world, as_user=member)

    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(member)
        await CloseUserAccountService(world.ports).archive_in_transaction(
            world.domain_context(), uow, user, JupiterArchivalReason.USER
        )

    assert await settings_of(world, device) is None
