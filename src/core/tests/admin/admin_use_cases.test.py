"""Tests for the admin use cases and for closing an account."""

import asyncio
import inspect
from types import SimpleNamespace
from typing import Any, ClassVar
from unittest.mock import patch

import jupiter.core.admin.use_case as use_case_package
import pytest
from jupiter.core.admin.use_case import (
    load_user,
    remove_user,
)
from jupiter.core.admin.use_case.create_invite import AdminCreateInviteUseCase
from jupiter.core.admin.use_case.find_invites import AdminFindInvitesUseCase
from jupiter.core.admin.use_case.find_users import (
    AdminFindUsersArgs,
    AdminFindUsersUseCase,
)
from jupiter.core.admin.use_case.load_invite import AdminLoadInviteUseCase
from jupiter.core.admin.use_case.load_license import AdminLoadLicenseUseCase
from jupiter.core.admin.use_case.load_license_info import AdminLoadLicenseInfoUseCase
from jupiter.core.admin.use_case.load_user import (
    AdminLoadUserArgs,
    AdminLoadUserUseCase,
)
from jupiter.core.admin.use_case.promote_to_admin import (
    PromoteToAdminArgs,
    PromoteToAdminUseCase,
)
from jupiter.core.admin.use_case.remove_user import (
    AdminRemoveUserArgs,
    AdminRemoveUserUseCase,
)
from jupiter.core.admin.use_case.revoke_invite import AdminRevokeInviteUseCase
from jupiter.core.application.use_case import close_account
from jupiter.core.application.use_case.close_account import (
    CloseAccountArgs,
    CloseAccountUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterLoggedInMutationContext,
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.hosting import Hosting
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError

_CTX = DomainContext(
    trace_id=TraceId.new(),
    mutation_id=MutationId.new(),
    event_source="test",
    action_timestamp=Timestamp.from_unix_timestamp(1_700_000_000),
    _context_str="test",
)

ADMIN_USE_CASES = [
    AdminFindUsersUseCase,
    AdminLoadUserUseCase,
    AdminCreateInviteUseCase,
    AdminFindInvitesUseCase,
    AdminLoadInviteUseCase,
    AdminLoadLicenseInfoUseCase,
    AdminLoadLicenseUseCase,
    AdminRevokeInviteUseCase,
    AdminRemoveUserUseCase,
    PromoteToAdminUseCase,
]


def _user(ref_id: str, role: UserRole, name: str = "Ada") -> User:
    user = User.new_standard_user_local(
        ctx=_CTX,
        role=role,
        email_address=EmailAddress(f"{name.lower()}{ref_id}@example.com"),
        name=UserName(name),
        feature_flag_controls=UserFeatureFlagsControls(controls={}),
        feature_flags={},
        verified=True,
    )
    return user.assign_ref_id(EntityId(ref_id))


def _use_case(cls: Any, **attrs: Any) -> Any:
    """A use case with only the parts the tests need."""
    the_use_case = object.__new__(cls)
    for key, value in attrs.items():
        setattr(the_use_case, key, value)
    return the_use_case


def _mutation_context(user: User) -> JupiterLoggedInMutationContext:
    return JupiterLoggedInMutationContext(
        domain_context=_CTX,
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(ref_id=EntityId("900")),  # type: ignore[arg-type]
    )


def _readonly_context(user: User) -> JupiterLoggedInReadonlyContext:
    return JupiterLoggedInReadonlyContext(
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def _global_properties(hosting: Hosting) -> Any:
    return SimpleNamespace(hosting=hosting)


class _Repo:
    """A user repository over a few users."""

    def __init__(self, users: list[User], archived: set[str] | None = None) -> None:
        self._users = users
        self._archived = archived or set()
        self.saved: list[User] = []

    async def find_all(self) -> list[User]:
        return [u for u in self._users if str(u.ref_id) not in self._archived]

    async def load_by_id(self, ref_id: EntityId, allow_archived: bool = False) -> User:
        for user in self._users:
            if user.ref_id == ref_id and (
                allow_archived or str(ref_id) not in self._archived
            ):
                return user
        raise EntityNotFoundError(f"No user {ref_id}")

    async def save(self, user: User) -> User:
        self.saved.append(user)
        return user


def _uow(users: list[User], archived: set[str] | None = None) -> Any:
    repo = _Repo(users, archived)
    return SimpleNamespace(get_for=lambda _entity: repo, get=lambda _repo: repo)


class _RecordingCloseService:
    """Stands in for the close service, and remembers what it was asked."""

    calls: ClassVar[list[tuple[str, Any]]] = []

    def __init__(self, ports: Any) -> None:
        pass

    async def archive_in_transaction(
        self, ctx: Any, uow: Any, user: User, reason: JupiterArchivalReason
    ) -> EntityId:
        self.calls.append(("archive", (user.ref_id, reason)))
        return EntityId("900")

    async def clean_up_after_commit(self, *args: Any) -> None:
        self.calls.append(("clean_up", args))


@pytest.fixture(autouse=True)
def _reset_close_service() -> None:
    _RecordingCloseService.calls = []


# Gating


def test_every_admin_use_case_is_in_the_list() -> None:
    """A new use case cannot be added to the admin package without being covered here."""
    found = {
        member
        for _, module in inspect.getmembers(use_case_package, inspect.ismodule)
        for _, member in inspect.getmembers(module, inspect.isclass)
        if member.__name__.endswith("UseCase") and member.__module__ == module.__name__
    }

    assert found == set(ADMIN_USE_CASES)


@pytest.mark.parametrize("use_case", ADMIN_USE_CASES)
class TestAdminGate:
    """Admin use cases are for admins on instances, and nobody on hosted."""

    def test_asks_for_the_admin_role(self, use_case: Any) -> None:
        """The annotation asks for the admin role, and nothing else."""
        assert tuple(use_case.get_only_for_use_case_context()) == (UserRole.ADMIN,)

    def test_standard_user_is_refused(self, use_case: Any) -> None:
        """A standard user is refused."""
        for context in (
            _mutation_context(_user("1", UserRole.STANDARD)),
            _readonly_context(_user("1", UserRole.STANDARD)),
        ):
            assert (
                context.allows(use_case.get_only_for_use_case_context())
                == UserRole.ADMIN
            )

    def test_admin_is_allowed(self, use_case: Any) -> None:
        """An admin is let through."""
        for context in (
            _mutation_context(_user("1", UserRole.ADMIN)),
            _readonly_context(_user("1", UserRole.ADMIN)),
        ):
            assert context.allows(use_case.get_only_for_use_case_context()) is None

    def test_absent_on_hosted(self, use_case: Any) -> None:
        """Hosted refuses it, whoever asks."""
        assert not JupiterGlobalProperties.allows(
            _global_properties(Hosting.HOSTED_GLOBAL),
            use_case.get_only_for_globally(),
            use_case.get_excluded_globally(),
        )
        assert JupiterGlobalProperties.allows(
            _global_properties(Hosting.SELF_HOSTED),
            use_case.get_only_for_globally(),
            use_case.get_excluded_globally(),
        )


# Behaviour


def test_find_users_gives_summaries_sorted_by_name() -> None:
    """Users who are still around come back as summaries, by name."""
    admin = _user("1", UserRole.ADMIN, "Zed")
    users = [
        admin,
        _user("2", UserRole.STANDARD, "bea"),
        _user("3", UserRole.STANDARD, "Al"),
    ]
    use_case = _use_case(AdminFindUsersUseCase)

    result = asyncio.run(
        use_case._perform_transactional_read(
            _uow(users, archived={"3"}), _readonly_context(admin), AdminFindUsersArgs()
        )
    )

    assert [str(s.name) for s in result.users] == ["bea", "Zed"]
    assert [s.role for s in result.users] == [UserRole.STANDARD, UserRole.ADMIN]


def test_load_user_of_an_archived_user_is_not_found() -> None:
    """An archived user is not found, like one that never was."""
    admin = _user("1", UserRole.ADMIN)
    gone = _user("2", UserRole.STANDARD, "Gone")
    use_case = _use_case(AdminLoadUserUseCase)

    with pytest.raises(EntityNotFoundError):
        asyncio.run(
            use_case._perform_transactional_read(
                _uow([admin, gone], archived={"2"}),
                _readonly_context(admin),
                AdminLoadUserArgs(ref_id=EntityId("2")),
            )
        )


def test_load_user_gives_the_details_for_the_admin() -> None:
    """The details are the summary, the auth methods and the workspace name."""
    admin = _user("1", UserRole.ADMIN)
    member = _user("2", UserRole.STANDARD, "Bob")
    users = _Repo([admin, member])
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
    use_case = _use_case(AdminLoadUserUseCase)

    with patch.object(load_user, "LoadLinkedAuthMethodsService", _Linked):
        result = asyncio.run(
            use_case._perform_transactional_read(
                uow, _readonly_context(admin), AdminLoadUserArgs(ref_id=EntityId("2"))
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


def _remove(admin: User, target_ref_id: str, users: list[User]) -> None:
    use_case = _use_case(AdminRemoveUserUseCase, _ports=SimpleNamespace())
    with patch.object(remove_user, "CloseUserAccountService", _RecordingCloseService):
        asyncio.run(
            use_case._perform_transactional_mutation(
                _uow(users),
                SimpleNamespace(),
                _mutation_context(admin),
                AdminRemoveUserArgs(ref_id=EntityId(target_ref_id)),
            )
        )


def test_remove_user_closes_the_account_for_the_admin_reason() -> None:
    """A standard user is closed with the admin as the reason."""
    admin = _user("1", UserRole.ADMIN)
    member = _user("2", UserRole.STANDARD, "Bob")

    _remove(admin, "2", [admin, member])

    assert _RecordingCloseService.calls == [
        ("archive", (EntityId("2"), JupiterArchivalReason.ADMIN))
    ]


def test_remove_user_refuses_the_admin_themselves() -> None:
    """An admin closes their own account the usual way."""
    admin = _user("1", UserRole.ADMIN)

    with pytest.raises(InputValidationError, match="yourself"):
        _remove(admin, "1", [admin])

    assert _RecordingCloseService.calls == []


def test_remove_user_refuses_another_admin() -> None:
    """Another admin cannot be removed."""
    admin = _user("1", UserRole.ADMIN)
    other = _user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="admin"):
        _remove(admin, "2", [admin, other])

    assert _RecordingCloseService.calls == []


def _promote(admin: User, target_ref_id: str, users: list[User]) -> _Repo:
    repo = _Repo(users)
    uow = SimpleNamespace(get_for=lambda _entity: repo)
    use_case = _use_case(PromoteToAdminUseCase, _ports=SimpleNamespace())
    asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            _mutation_context(admin),
            PromoteToAdminArgs(ref_id=EntityId(target_ref_id)),
        )
    )
    return repo


def test_promote_makes_a_standard_user_an_admin() -> None:
    """The user comes back saved with the admin role, and nobody else changes."""
    admin = _user("1", UserRole.ADMIN)
    member = _user("2", UserRole.STANDARD, "Bob")

    repo = _promote(admin, "2", [admin, member])

    assert [(u.ref_id, u.role) for u in repo.saved] == [(EntityId("2"), UserRole.ADMIN)]


def test_promote_refuses_an_admin() -> None:
    """There is nothing to do for someone who is one already."""
    admin = _user("1", UserRole.ADMIN)
    other = _user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="already an admin"):
        _promote(admin, "2", [admin, other])


def test_promote_of_an_archived_user_is_not_found() -> None:
    """A removed user is not found, so cannot be made an admin."""
    admin = _user("1", UserRole.ADMIN)
    gone = _user("2", UserRole.STANDARD, "Gone")
    repo = _Repo([admin, gone], archived={"2"})
    uow = SimpleNamespace(get_for=lambda _entity: repo)
    use_case = _use_case(PromoteToAdminUseCase, _ports=SimpleNamespace())

    with pytest.raises(EntityNotFoundError):
        asyncio.run(
            use_case._perform_transactional_mutation(
                uow,
                SimpleNamespace(),
                _mutation_context(admin),
                PromoteToAdminArgs(ref_id=EntityId("2")),
            )
        )

    assert repo.saved == []


# Closing an account


def _close(user: User, users: list[User], hosting: Hosting) -> None:
    use_case = _use_case(
        CloseAccountUseCase,
        _ports=SimpleNamespace(),
        _global_properties=_global_properties(hosting),
    )
    with patch.object(close_account, "CloseUserAccountService", _RecordingCloseService):
        asyncio.run(
            use_case._perform_transactional_mutation(
                _uow(users),
                SimpleNamespace(),
                _mutation_context(user),
                CloseAccountArgs(),
            )
        )


def test_an_admin_cannot_close_their_account() -> None:
    """Whether or not there are other admins: they are neither removed nor demoted."""
    admin = _user("1", UserRole.ADMIN)
    other = _user("2", UserRole.ADMIN, "Bob")

    with pytest.raises(InputValidationError, match="admin cannot close"):
        _close(admin, [admin, other], Hosting.SELF_HOSTED)

    assert _RecordingCloseService.calls == []


def test_a_standard_user_can_close_their_account() -> None:
    """Closing is as before, for the user, with their own reason."""
    admin = _user("1", UserRole.ADMIN)
    member = _user("2", UserRole.STANDARD, "Bob")

    _close(member, [admin, member], Hosting.SELF_HOSTED)

    assert _RecordingCloseService.calls == [
        ("archive", (EntityId("2"), JupiterArchivalReason.USER))
    ]


def test_nothing_changes_on_hosted() -> None:
    """Roles grant nothing on hosted, so there is no admin to keep."""
    admin = _user("1", UserRole.ADMIN)

    _close(admin, [admin], Hosting.HOSTED_GLOBAL)

    assert _RecordingCloseService.calls == [
        ("archive", (EntityId("1"), JupiterArchivalReason.USER))
    ]
