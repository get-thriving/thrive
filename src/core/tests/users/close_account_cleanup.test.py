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
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.auth.service.urgent_clear_auth_info_for_user import (
    UrgentClearAuthInfoForUser,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.service import close_user_account
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext

_CREATED = Timestamp.from_unix_timestamp(1_700_000_000)

# What the Apple doubles hold before the revoke, and what stands in for it after.
_STORED = "stored-by-the-test"
_CLEARED = "cleared-by-the-test"
_DAY = timedelta(days=1)


def _ctx(at: Timestamp) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


def _after(days: int) -> Timestamp:
    return Timestamp(_CREATED.the_ts + days * _DAY)


def _user(ref_id: str) -> User:
    user = User.new_standard_user_local(
        ctx=_ctx(_CREATED),
        role=UserRole.STANDARD,
        email_address=EmailAddress(f"user{ref_id}@example.com"),
        name=UserName("Ada"),
        feature_flag_controls=UserFeatureFlagsControls(controls={}),
        feature_flags={},
        verified=True,
    )
    return user.assign_ref_id(EntityId(ref_id))


def _closed(ref_id: str, reason: JupiterArchivalReason, closed_after_days: int) -> User:
    return _user(ref_id).mark_archived(_ctx(_after(closed_after_days)), reason)


def _link(user: User) -> UserWorkspaceLink:
    link = UserWorkspaceLink.new_user_workspace_link(
        _ctx(_CREATED), user.ref_id, EntityId(f"w{user.ref_id}")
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
    users: list[User], links: list[UserWorkspaceLink], now_after_days: int
) -> list[EntityId]:
    """Run the cron, giving the ref ids of the users it destroyed."""
    destroyed: list[EntityId] = []

    async def destroyer(ctx: Any, uow: Any, entity_type: Any, ref_id: EntityId) -> None:
        destroyed.append(ref_id)

    class _Service:
        def __init__(self, *args: Any) -> None:
            pass

        async def do_it(self, *args: Any) -> None:
            return None

    engine = SimpleNamespace(get_unit_of_work=lambda: _Uow(users, links))
    use_case = object.__new__(ClearAbandonedUsersUseCase)
    use_case._ports = SimpleNamespace(  # type: ignore[attr-defined, assignment]
        domain_storage_engine=engine, image_store=None
    )
    use_case._time_provider = SimpleNamespace(  # type: ignore[attr-defined, misc, assignment]
        get_current_time=lambda: _after(now_after_days)
    )
    context = SimpleNamespace(domain_context=_ctx(_after(now_after_days)))

    with (
        patch.object(clear_abandoned_users, "CloseUserAccountService", _CloseService),
        patch.object(clear_abandoned_users, "generic_destroyer", destroyer),
        patch.object(clear_abandoned_users, "RemoveOwnerImageObjectsService", _Service),
        patch.object(clear_abandoned_users, "RemoveOwnerImageRowsService", _Service),
    ):
        asyncio.run(
            use_case._execute(context, ClearAbandonedUsersArgs())  # type: ignore[arg-type]
        )
    return destroyed


class TestFinishClosingAccounts:
    """Accounts closed recently get their cleanup again."""

    def test_user_and_admin_closures_are_finished(self) -> None:
        """Closed by the user or by an admin, either way."""
        by_user = _closed("1", JupiterArchivalReason.USER, 10)
        by_admin = _closed("2", JupiterArchivalReason.ADMIN, 10)

        _run_cron(
            [by_user, by_admin], [_link(by_user), _link(by_admin)], now_after_days=11
        )

        assert _CloseService.cleaned == [
            (EntityId("1"), EntityId("w1")),
            (EntityId("2"), EntityId("w2")),
        ]

    def test_old_closures_are_left_alone(self) -> None:
        """After the window, it stops trying."""
        old = _closed("1", JupiterArchivalReason.USER, 10)

        _run_cron([old], [_link(old)], now_after_days=10 + 31)

        assert _CloseService.cleaned == []

    def test_other_archival_reasons_are_left_alone(self) -> None:
        """An archive by the garbage collector is not a closed account."""
        gc = _closed("1", JupiterArchivalReason.GC, 10)

        _run_cron([gc], [_link(gc)], now_after_days=11)

        assert _CloseService.cleaned == []

    def test_open_accounts_are_left_alone(self) -> None:
        """An account that is open has nothing to finish."""
        open_user = _user("1")

        _run_cron([open_user], [_link(open_user)], now_after_days=11)

        assert _CloseService.cleaned == []

    def test_one_failure_does_not_stop_the_others(self) -> None:
        """Each account is its own attempt."""
        first = _closed("1", JupiterArchivalReason.USER, 10)
        second = _closed("2", JupiterArchivalReason.USER, 10)
        _CloseService.failing_for = {first.ref_id}

        _run_cron([first, second], [_link(first), _link(second)], now_after_days=11)

        assert _CloseService.cleaned == [(EntityId("2"), EntityId("w2"))]

    def test_closed_without_a_link_is_skipped(self) -> None:
        """No workspace link means there is no workspace to clean up after."""
        no_link = _closed("1", JupiterArchivalReason.USER, 3)

        destroyed = _run_cron([no_link], [], now_after_days=5)

        assert _CloseService.cleaned == []
        # Created less than the abandoned age ago, so it stays too.
        assert destroyed == []

    def test_abandoned_user_removed_is_not_cleaned_up(self) -> None:
        """A closed user with no link, old enough to be removed, is just removed."""
        no_link = _closed("1", JupiterArchivalReason.USER, 10)

        destroyed = _run_cron([no_link], [], now_after_days=20)

        assert destroyed == [EntityId("1")]
        assert _CloseService.cleaned == []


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
            _ctx(_CREATED),
            _user("1"),
        )
    )
    return repo.auth_apple


class TestAppleRevoke:
    """The Apple token is only dropped once Apple has revoked it."""

    def test_accepted_revoke_clears_the_token(self) -> None:
        """Apple took it, so ours goes."""
        apple = _Apple(fails=False)

        auth_apple = _revoke(apple)

        assert apple.revoked == [_STORED]
        assert auth_apple.refresh_token == _CLEARED
        assert auth_apple.refresh_token_expired

    def test_failed_revoke_keeps_the_token_to_try_again(self) -> None:
        """Apple didn't, so the cron has something to retry with."""
        auth_apple = _revoke(_Apple(fails=True))

        assert auth_apple.refresh_token == _STORED
        assert not auth_apple.refresh_token_expired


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
                _ctx(_CREATED), _user("1"), EntityId("2")
            )
        )


class TestStoppingTheBilling:
    """Closing an account cancels what the user pays for, whatever Stripe says."""

    def test_the_subscriptions_of_the_user_are_canceled(self) -> None:
        canceled_for: list[EntityId] = []

        class _Cancel(_Nothing):
            async def do_it(self, user_ref_id: EntityId) -> int:  # type: ignore[override]
                canceled_for.append(user_ref_id)
                return 1

        _clean_up(_Cancel)

        assert canceled_for == [EntityId("1")]

    def test_stripe_failing_does_not_fail_the_closing(self) -> None:
        """The account is closed either way, and the daily clean-up tries again."""

        class _Failing(_Nothing):
            async def do_it(self, user_ref_id: EntityId) -> int:  # type: ignore[override]
                raise RuntimeError("Stripe is down")

        _clean_up(_Failing)
