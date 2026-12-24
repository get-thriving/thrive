"""Tests for finishing the closing of accounts in the clear-abandoned-users cron."""

import asyncio
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, ClassVar
from unittest.mock import patch

import pytest
from jupiter.core.application.use_case import clear_abandoned_users
from jupiter.core.application.use_case.clear_abandoned_users import (
    ClearAbandonedUsersArgs,
    ClearAbandonedUsersUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CREATED = DEFAULT_TEST_TIME
_DAY = timedelta(days=1)


def _after(days: int) -> Timestamp:
    return Timestamp(_CREATED.the_ts + days * _DAY)


def _closed(ref_id: str, reason: JupiterArchivalReason, closed_after_days: int) -> User:
    return local_user(ref_id).mark_archived(
        make_domain_context(_after(closed_after_days)), reason
    )


def _link(user: User) -> UserWorkspaceLink:
    link = UserWorkspaceLink.new_user_workspace_link(
        make_domain_context(), user.ref_id, EntityId(f"w{user.ref_id}")
    )
    return link.assign_ref_id(EntityId(f"l{user.ref_id}"))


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


class _CloseService:
    """Stands in for the close service, and remembers who it cleaned up after."""

    cleaned: ClassVar[list[tuple[EntityId, EntityId]]] = []
    failing_for: ClassVar[set[EntityId]] = set()

    def __init__(self, ports: Any) -> None:
        pass

    async def clean_up_after_commit(
        self, ctx: Any, user: User, workspace_ref_id: EntityId
    ) -> None:
        if user.ref_id in self.failing_for:
            raise RuntimeError("the store is down")
        self.cleaned.append((user.ref_id, workspace_ref_id))


@pytest.fixture(autouse=True)
def _reset() -> None:
    _CloseService.cleaned = []
    _CloseService.failing_for = set()


def _run_cron(
    users: list[User],
    links: list[UserWorkspaceLink],
    now_after_days: int,
    failing_to_destroy: frozenset[EntityId] = frozenset(),
    failing_images_of: frozenset[EntityId] = frozenset(),
) -> list[EntityId]:
    """Run the cron, giving the ref ids of the users it destroyed."""
    destroyed: list[EntityId] = []

    async def destroyer(ctx: Any, uow: Any, entity_type: Any, ref_id: EntityId) -> None:
        if ref_id in failing_to_destroy:
            raise RuntimeError("Bad data")
        destroyed.append(ref_id)

    class _Service:
        def __init__(self, *args: Any) -> None:
            pass

        async def do_it(self, *args: Any) -> None:
            return None

    class _ImageObjects(_Service):
        async def do_it(self, owner: Any) -> None:
            if owner.ref_id in failing_images_of:
                raise RuntimeError("The store is down")

    engine = SimpleNamespace(get_unit_of_work=lambda: _Uow(users, links))
    use_case = object.__new__(ClearAbandonedUsersUseCase)
    use_case._ports = SimpleNamespace(  # type: ignore[attr-defined, assignment]
        domain_storage_engine=engine, image_store=None
    )
    use_case._time_provider = SimpleNamespace(  # type: ignore[attr-defined, misc, assignment]
        get_current_time=lambda: _after(now_after_days)
    )
    context = SimpleNamespace(
        domain_context=make_domain_context(_after(now_after_days))
    )

    with (
        patch.object(clear_abandoned_users, "CloseUserAccountService", _CloseService),
        patch.object(clear_abandoned_users, "generic_destroyer", destroyer),
        patch.object(
            clear_abandoned_users, "RemoveOwnerImageObjectsService", _ImageObjects
        ),
        patch.object(clear_abandoned_users, "RemoveOwnerImageRowsService", _Service),
        patch.object(clear_abandoned_users, "KeepInstanceLicensesService", _Service),
    ):
        asyncio.run(
            use_case._execute(context, ClearAbandonedUsersArgs())  # type: ignore[arg-type]
        )
    return destroyed


# Accounts closed recently get their cleanup again.
def test_user_and_admin_closures_are_finished() -> None:
    """Closed by the user or by an admin, either way."""
    by_user = _closed("1", JupiterArchivalReason.USER, 10)
    by_admin = _closed("2", JupiterArchivalReason.ADMIN, 10)

    _run_cron([by_user, by_admin], [_link(by_user), _link(by_admin)], now_after_days=11)

    assert _CloseService.cleaned == [
        (EntityId("1"), EntityId("w1")),
        (EntityId("2"), EntityId("w2")),
    ]


def test_old_closures_are_left_alone() -> None:
    """After the window, it stops trying."""
    old = _closed("1", JupiterArchivalReason.USER, 10)

    _run_cron([old], [_link(old)], now_after_days=10 + 31)

    assert _CloseService.cleaned == []


def test_other_archival_reasons_are_left_alone() -> None:
    """An archive by the garbage collector is not a closed account."""
    gc = _closed("1", JupiterArchivalReason.GC, 10)

    _run_cron([gc], [_link(gc)], now_after_days=11)

    assert _CloseService.cleaned == []


def test_open_accounts_are_left_alone() -> None:
    """An account that is open has nothing to finish."""
    open_user = local_user("1")

    _run_cron([open_user], [_link(open_user)], now_after_days=11)

    assert _CloseService.cleaned == []


def test_one_failure_does_not_stop_the_others() -> None:
    """Each account is its own attempt."""
    first = _closed("1", JupiterArchivalReason.USER, 10)
    second = _closed("2", JupiterArchivalReason.USER, 10)
    _CloseService.failing_for = {first.ref_id}

    _run_cron([first, second], [_link(first), _link(second)], now_after_days=11)

    assert _CloseService.cleaned == [(EntityId("2"), EntityId("w2"))]


def test_closed_without_a_link_is_skipped() -> None:
    """No workspace link means there is no workspace to clean up after."""
    no_link = _closed("1", JupiterArchivalReason.USER, 3)

    destroyed = _run_cron([no_link], [], now_after_days=5)

    assert _CloseService.cleaned == []
    # Created less than the abandoned age ago, so it stays too.
    assert destroyed == []


def test_abandoned_user_removed_is_not_cleaned_up() -> None:
    """A closed user with no link, old enough to be removed, is just removed."""
    no_link = _closed("1", JupiterArchivalReason.USER, 10)

    destroyed = _run_cron([no_link], [], now_after_days=20)

    assert destroyed == [EntityId("1")]
    assert _CloseService.cleaned == []


def test_a_user_that_cannot_be_removed_does_not_stop_the_others() -> None:
    """Its error is logged, and it is tried again the next day."""
    first = local_user("1")
    second = local_user("2")

    destroyed = _run_cron(
        [first, second],
        [],
        now_after_days=20,
        failing_to_destroy=frozenset({first.ref_id}),
    )

    assert destroyed == [EntityId("2")]


async def test_an_abandoned_first_user_leaves_the_instance_its_license(
    world: World,
) -> None:
    """Those who stay are not read-only, and on the same license as before."""
    bob = await world.sign_up_without_a_workspace(EmailAddress("bob@example.com"))
    async with world.uow() as uow:
        bobs_domain = await uow.get_for(LicenseDomain).load_by_parent(bob)
        [instance] = await uow.get(LicenseRepository).find_all_for_holder(
            LicenseHolderKind.INSTANCE
        )
        # As if Bob had signed up first, and never made a workspace.
        await uow.get_for(License).save(
            instance.move_to(world.domain_context(), bobs_domain.ref_id)
        )
    world.time.advance(days=8)

    await world.execute(ClearAbandonedUsersUseCase, ClearAbandonedUsersArgs())

    async with world.uow() as uow:
        assert await uow.get_for(User).find_all(allow_archived=True) == [
            await world.user()
        ]
        [kept] = await uow.get(LicenseRepository).find_all_for_holder(
            LicenseHolderKind.INSTANCE
        )
        adas_domain = await uow.get_for(LicenseDomain).load_by_parent(world.user_ref_id)
    assert kept.jti == instance.jti
    assert kept.license_domain.ref_id == adas_domain.ref_id
    await a_todo(world, "Still writable")


def test_a_user_whose_pictures_cannot_be_removed_stays_for_tomorrow() -> None:
    """Their rows outlive the objects, so nobody loses track of a picture."""
    first = local_user("1")
    second = local_user("2")

    destroyed = _run_cron(
        [first, second],
        [],
        now_after_days=20,
        failing_images_of=frozenset({first.ref_id}),
    )

    assert destroyed == [EntityId("2")]
