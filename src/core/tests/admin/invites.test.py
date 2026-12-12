"""Tests for invites: the entity, the admin use cases, and signing up with one."""

import asyncio
from types import SimpleNamespace
from typing import Any, ClassVar
from unittest.mock import patch

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite import (
    INVITE_EXPIRES_IN_DAYS,
    Invite,
    InviteRepository,
)
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.service.check_seats import CheckSeatsService
from jupiter.core.admin.use_case.create_invite import (
    AdminCreateInviteArgs,
    AdminCreateInviteUseCase,
)
from jupiter.core.admin.use_case.find_invites import (
    AdminFindInvitesArgs,
    AdminFindInvitesUseCase,
)
from jupiter.core.admin.use_case.load_invite import (
    AdminLoadInviteArgs,
    AdminLoadInviteUseCase,
)
from jupiter.core.admin.use_case.revoke_invite import (
    AdminRevokeInviteArgs,
    AdminRevokeInviteUseCase,
)
from jupiter.core.application.use_case import (
    init_create_first_user,
    init_create_user_invite,
)
from jupiter.core.application.use_case.init import InitUseCase
from jupiter.core.application.use_case.init_create_first_user import (
    InitCreateFirstUserArgs,
    InitCreateFirstUserUseCase,
)
from jupiter.core.application.use_case.init_create_user_invite import (
    InitCreateUserInviteArgs,
    InitCreateUserInviteUseCase,
)
from jupiter.core.application.use_case.init_create_user_local import (
    InitCreateUserLocalUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_apple import (
    InitCreateUserOrLoginAppleUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_apple_native import (
    InitCreateUserOrLoginAppleNativeUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_google import (
    InitCreateUserOrLoginGoogleUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_google_native import (
    InitCreateUserOrLoginGoogleNativeUseCase,
)
from jupiter.core.application.use_case.init_load_user_invite import (
    InitLoadUserInviteArgs,
    InitLoadUserInviteUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.url_path import UrlPath
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterLoggedInMutationContext,
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.hosting import Hosting
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import (
    User,
    UserNotFoundError,
    UserRepository,
)
from jupiter.core.users.service.create_local_user import CreateLocalUserService
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError

_START = Timestamp.from_unix_timestamp(1_700_000_000)
_DAY_MINUTES = 24 * 60

# What the stamper double hands out, in place of a real auth token.
_STAMPED = "stamped-by-the-test"


def _ctx(days_after_start: float = 0) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=_START.add_minutes(int(days_after_start * _DAY_MINUTES)),
        _context_str="test",
    )


def _user(ref_id: str, role: UserRole = UserRole.STANDARD, name: str = "Ada") -> User:
    user = User.new_standard_user_local(
        ctx=_ctx(),
        role=role,
        email_address=EmailAddress(f"{name.lower()}{ref_id}@example.com"),
        name=UserName(name),
        feature_flag_controls=UserFeatureFlagsControls(controls={}),
        feature_flags={},
        verified=True,
    )
    return user.assign_ref_id(EntityId(ref_id))


def _invite(
    ref_id: str = "10",
    email: str = "bob@example.com",
    note: str | None = None,
    invited_by: str = "1",
) -> Invite:
    invite = Invite.new_invite(
        _ctx(),
        admin_domain_ref_id=EntityId(f"d{invited_by}"),
        email_address=EmailAddress(email),
        note=InviteNote(note) if note else None,
    )
    return invite.assign_ref_id(EntityId(ref_id))


class _InviteRepo:
    def __init__(self, invites: list[Invite]) -> None:
        self.invites = invites

    async def find_all_generic(self, allow_archived: bool = False) -> list[Invite]:
        return [i for i in self.invites if allow_archived or not i.archived]

    async def load_by_id(
        self, ref_id: EntityId, allow_archived: bool = False
    ) -> Invite:
        for invite in self.invites:
            if invite.ref_id == ref_id:
                return invite
        raise KeyError(ref_id)

    async def load_by_external_id(
        self, external_id: Any, allow_archived: bool = False
    ) -> Invite:
        for invite in self.invites:
            if invite.external_id == external_id and (
                allow_archived or not invite.archived
            ):
                return invite
        raise KeyError(external_id)

    async def create(self, invite: Invite) -> Invite:
        invite = invite.assign_ref_id(EntityId(str(100 + len(self.invites))))
        self.invites.append(invite)
        return invite

    async def save(self, invite: Invite) -> Invite:
        self.invites = [
            invite if i.ref_id == invite.ref_id else i for i in self.invites
        ]
        return invite


class _AdminDomainRepo:
    """Every user has an admin domain, with the ref id `d` and theirs."""

    def __init__(self, users: list[User]) -> None:
        self._users = users

    def _all(self) -> list[AdminDomain]:
        return [
            AdminDomain.new_admin_domain(_ctx(), user.ref_id).assign_ref_id(
                EntityId(f"d{user.ref_id}")
            )
            for user in self._users
        ]

    async def load_by_parent(self, parent_ref_id: EntityId) -> AdminDomain:
        for admin_domain in self._all():
            if admin_domain.user.ref_id == parent_ref_id:
                return admin_domain
        raise KeyError(parent_ref_id)

    async def load_by_id(
        self, ref_id: EntityId, allow_archived: bool = False
    ) -> AdminDomain:
        for admin_domain in self._all():
            if admin_domain.ref_id == ref_id:
                return admin_domain
        raise KeyError(ref_id)


class _UserRepo:
    def __init__(self, users: list[User]) -> None:
        self.users = users

    async def load_by_id(self, ref_id: EntityId, allow_archived: bool = False) -> User:
        for user in self.users:
            if user.ref_id == ref_id:
                return user
        raise KeyError(ref_id)

    async def load_by_email_address(self, email_address: EmailAddress) -> User:
        for user in self.users:
            if user.email_address == email_address:
                return user
        raise UserNotFoundError("no such user")

    async def has_any(self) -> bool:
        return len(self.users) > 0


class _Uow:
    def __init__(self, users: list[User], invites: list[Invite]) -> None:
        self.users = _UserRepo(users)
        self.admin_domains = _AdminDomainRepo(users)
        self.invites = _InviteRepo(invites)

    def get(self, repo_type: type) -> Any:
        if repo_type is UserRepository:
            return self.users
        if repo_type is InviteRepository:
            return self.invites
        raise KeyError(repo_type)

    def get_for(self, entity_type: type) -> Any:
        if entity_type is Invite:
            return self.invites
        if entity_type is AdminDomain:
            return self.admin_domains
        if entity_type is User:
            return self.users
        raise KeyError(entity_type)

    async def __aenter__(self) -> "_Uow":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


def _use_case(cls: Any, **attrs: Any) -> Any:
    the_use_case = object.__new__(cls)
    for key, value in attrs.items():
        setattr(the_use_case, key, value)
    return the_use_case


def _mutation_context(user: User, days: float = 0) -> JupiterLoggedInMutationContext:
    return JupiterLoggedInMutationContext(
        domain_context=_ctx(days),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def _readonly_context(user: User) -> JupiterLoggedInReadonlyContext:
    return JupiterLoggedInReadonlyContext(
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


class _Time:
    def __init__(self, days: float = 0) -> None:
        self._days = days

    def get_current_time(self) -> Timestamp:
        return _START.add_minutes(int(self._days * _DAY_MINUTES))


@pytest.fixture(autouse=True)
def _seats_are_not_in_play(monkeypatch: pytest.MonkeyPatch) -> None:
    """Seats have tests of their own; here the license has room for everyone."""

    async def has_room(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(CheckSeatsService, "check_can_invite", has_room)
    monkeypatch.setattr(CheckSeatsService, "check_can_sign_up_from_invite", has_room)
    properties = SimpleNamespace(hosting=Hosting.SELF_HOSTED)
    for cls in (AdminCreateInviteUseCase, InitCreateUserInviteUseCase):
        monkeypatch.setattr(cls, "_global_properties", properties, raising=False)


# The entity


class TestInviteStatus:
    """Where an invite is in its life."""

    def test_new_invite_is_pending_for_thirty_days(self) -> None:
        """It is good for 30 days, and expired from then on."""
        invite = _invite()

        assert INVITE_EXPIRES_IN_DAYS == 30
        assert invite.status_at(_ctx(29.9).action_timestamp) == InviteStatus.PENDING
        assert invite.status_at(_ctx(30).action_timestamp) == InviteStatus.EXPIRED

    def test_used_invite_stays_used_after_it_expires(self) -> None:
        """Used is what it is, however long ago."""
        invite = _invite().mark_used(_ctx(1), EntityId("5"))

        assert invite.status_at(_ctx(1).action_timestamp) == InviteStatus.USED
        assert invite.status_at(_ctx(90).action_timestamp) == InviteStatus.USED

    def test_archived_invite_is_revoked(self) -> None:
        """Archiving one is revoking it."""
        invite = _invite().mark_archived(_ctx(1), JupiterArchivalReason.ADMIN)

        assert invite.status_at(_ctx(1).action_timestamp) == InviteStatus.REVOKED

    @pytest.mark.parametrize(
        ("days", "revoked", "used", "message"),
        [
            (31, False, False, "expired"),
            (1, True, False, "revoked"),
            (1, False, True, "already used"),
        ],
    )
    def test_cannot_be_used_unless_pending(
        self, days: float, revoked: bool, used: bool, message: str
    ) -> None:
        """Each way of not being pending says so."""
        invite = _invite()
        if used:
            invite = invite.mark_used(_ctx(0), EntityId("5"))
        if revoked:
            invite = invite.mark_archived(_ctx(0), JupiterArchivalReason.ADMIN)

        with pytest.raises(InputValidationError, match=message):
            invite.check_can_be_used(_ctx(days).action_timestamp)

    def test_cannot_be_used_twice(self) -> None:
        """Marking one used a second time fails."""
        invite = _invite().mark_used(_ctx(1), EntityId("5"))

        with pytest.raises(InputValidationError, match="already used"):
            invite.mark_used(_ctx(2), EntityId("6"))


# Admin use cases


def _create(
    admin: User,
    uow: _Uow,
    email: str,
    note: str | None = None,
    days: float = 0,
) -> Any:
    use_case = _use_case(AdminCreateInviteUseCase)
    return asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            _mutation_context(admin, days),
            AdminCreateInviteArgs(
                email_address=EmailAddress(email),
                note=InviteNote(note) if note else None,
            ),
        )
    )


class TestAdminCreateInvite:
    """Creating an invite."""

    def test_creates_a_pending_invite_with_a_note(self) -> None:
        """It is for the address, from the admin, with the note."""
        admin = _user("1", UserRole.ADMIN)
        uow = _Uow([admin], [])

        result = _create(admin, uow, "bob@example.com", note="Bob from the club")

        assert result.new_invite.status == InviteStatus.PENDING
        assert str(result.new_invite.email_address) == "bob@example.com"
        assert str(result.new_invite.note) == "Bob from the club"
        [stored] = uow.invites.invites
        assert stored.admin_domain.ref_id == EntityId(f"d{admin.ref_id}")
        assert stored.used_by_user_ref_id is None

    def test_each_invite_has_its_own_hard_to_guess_id(self) -> None:
        """The external id is a random GUID, not the ref id."""
        admin = _user("1", UserRole.ADMIN)
        uow = _Uow([admin], [])

        _create(admin, uow, "bob@example.com")
        _create(admin, uow, "carol@example.com")

        first, second = uow.invites.invites
        assert first.external_id != second.external_id
        assert str(first.external_id) != str(first.ref_id)
        assert len(str(first.external_id)) == 36

    def test_refuses_an_address_with_an_account(self) -> None:
        """Someone who is already here needs no invite."""
        admin = _user("1", UserRole.ADMIN)
        member = _user("2", name="Bob")
        uow = _Uow([admin, member], [])

        with pytest.raises(InputValidationError, match="already has an account"):
            _create(admin, uow, str(member.email_address))

    def test_refuses_an_address_with_a_closed_account(self) -> None:
        """A closed account can't be used to sign up again."""
        admin = _user("1", UserRole.ADMIN)
        closed = _user("2", name="Bob").mark_archived(
            _ctx(), JupiterArchivalReason.USER
        )
        uow = _Uow([admin, closed], [])

        with pytest.raises(InputValidationError, match="was closed"):
            _create(admin, uow, str(closed.email_address))

    def test_refuses_a_second_pending_invite_for_an_address(self) -> None:
        """One live invite per address."""
        admin = _user("1", UserRole.ADMIN)
        uow = _Uow([admin], [_invite(email="bob@example.com")])

        with pytest.raises(InputValidationError, match="pending invite"):
            _create(admin, uow, "bob@example.com")

    def test_another_admins_pending_invite_counts_too(self) -> None:
        """The invites of all admins are looked at, not only the ones under mine."""
        first = _user("1", UserRole.ADMIN)
        second = _user("2", UserRole.ADMIN, name="Grace")
        uow = _Uow([first, second], [_invite(email="bob@example.com", invited_by="1")])

        with pytest.raises(InputValidationError, match="pending invite"):
            _create(second, uow, "bob@example.com")

    def test_the_invite_sits_under_the_admin_domain_of_whoever_makes_it(self) -> None:
        """Two admins, each invite under its own maker's trunk."""
        first = _user("1", UserRole.ADMIN)
        second = _user("2", UserRole.ADMIN, name="Grace")
        uow = _Uow([first, second], [])

        _create(first, uow, "bob@example.com")
        _create(second, uow, "carol@example.com")

        assert [invite.admin_domain.ref_id for invite in uow.invites.invites] == [
            EntityId("d1"),
            EntityId("d2"),
        ]

    def test_allows_a_new_invite_once_the_old_one_is_gone(self) -> None:
        """An expired, used or revoked invite doesn't stand in the way."""
        admin = _user("1", UserRole.ADMIN)
        expired = _invite("10", "bob@example.com")
        revoked = _invite("11", "bob@example.com").mark_archived(
            _ctx(), JupiterArchivalReason.ADMIN
        )
        uow = _Uow([admin], [expired, revoked])

        result = _create(admin, uow, "bob@example.com", days=31)

        assert result.new_invite.status == InviteStatus.PENDING


class TestAdminFindAndLoadInvites:
    """Listing and loading invites."""

    def test_find_gives_all_of_them_newest_first_with_status(self) -> None:
        """Revoked and used ones are there too."""
        admin = _user("1", UserRole.ADMIN)
        old = _invite("10", "old@example.com")
        newer = Invite.new_invite(
            _ctx(2),
            admin_domain_ref_id=EntityId(f"d{admin.ref_id}"),
            email_address=EmailAddress("new@example.com"),
            note=None,
        ).assign_ref_id(EntityId("11"))
        revoked = _invite("12", "gone@example.com").mark_archived(
            _ctx(1), JupiterArchivalReason.ADMIN
        )
        uow = _Uow([admin], [old, newer, revoked])
        use_case = _use_case(AdminFindInvitesUseCase, _time_provider=_Time(3))

        result = asyncio.run(
            use_case._perform_transactional_read(
                uow, _readonly_context(admin), AdminFindInvitesArgs()
            )
        )

        assert str(result.invites[0].email_address) == "new@example.com"
        assert {str(i.email_address): i.status for i in result.invites} == {
            "old@example.com": InviteStatus.PENDING,
            "new@example.com": InviteStatus.PENDING,
            "gone@example.com": InviteStatus.REVOKED,
        }

    def test_load_gives_the_invite_and_the_path_to_take_it_up_at(self) -> None:
        """The path is the global one, and the link is the web UI's to build."""
        admin = _user("1", UserRole.ADMIN)
        invite = _invite("10")
        uow = _Uow([admin], [invite])
        use_case = _use_case(
            AdminLoadInviteUseCase,
            _time_provider=_Time(0),
            _global_properties=SimpleNamespace(
                webui_invite_path=UrlPath(
                    "/app/lifecycle/init/local/create-user-invite"
                )
            ),
        )

        result = asyncio.run(
            use_case._perform_transactional_read(
                uow, _readonly_context(admin), AdminLoadInviteArgs(ref_id=invite.ref_id)
            )
        )

        assert result.invite.external_id == invite.external_id
        assert str(result.invite_path) == "/app/lifecycle/init/local/create-user-invite"


def _revoke(admin: User, uow: _Uow, ref_id: str, days: float = 0) -> None:
    use_case = _use_case(AdminRevokeInviteUseCase)
    asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            _mutation_context(admin, days),
            AdminRevokeInviteArgs(ref_id=EntityId(ref_id)),
        )
    )


class TestAdminRevokeInvite:
    """Revoking an invite."""

    def test_revokes_a_pending_invite(self) -> None:
        """It is archived by the admin, and the link no longer works."""
        admin = _user("1", UserRole.ADMIN)
        uow = _Uow([admin], [_invite("10")])

        _revoke(admin, uow, "10")

        [stored] = uow.invites.invites
        assert stored.archived
        assert stored.archival_reason == JupiterArchivalReason.ADMIN.value
        assert stored.status_at(_ctx().action_timestamp) == InviteStatus.REVOKED

    @pytest.mark.parametrize("state", ["used", "revoked", "expired"])
    def test_refuses_an_invite_that_is_not_pending(self, state: str) -> None:
        """Only one that can still be used is worth taking back."""
        admin = _user("1", UserRole.ADMIN)
        invite = _invite("10")
        days = 0.0
        if state == "used":
            invite = invite.mark_used(_ctx(), EntityId("5"))
        elif state == "revoked":
            invite = invite.mark_archived(_ctx(), JupiterArchivalReason.ADMIN)
        else:
            days = 31
        uow = _Uow([admin], [invite])

        with pytest.raises(InputValidationError, match=state):
            _revoke(admin, uow, "10", days)


# Signing up


class _CreateLocalUserService:
    """Stands in for the service that makes the user."""

    created: ClassVar[list[tuple[UserRole, EmailAddress]]] = []

    def __init__(self, *args: Any) -> None:
        pass

    async def create_in_transaction(
        self,
        ctx: Any,
        uow: Any,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        password: Any,
        password_repeat: Any,
    ) -> User:
        self.created.append((role, email_address))
        return _user("50", role, name="Bob")

    async def needs_first_user(self, uow: Any) -> bool:
        return not await uow.get(UserRepository).has_any()

    async def finish_after_commit(self, ctx: Any, user: User) -> None:
        return None


@pytest.fixture(autouse=True)
def _reset_service() -> None:
    _CreateLocalUserService.created = []


def _guest_use_case(cls: Any, uow: _Uow, days: float = 0) -> Any:
    return _use_case(
        cls,
        _ports=SimpleNamespace(
            domain_storage_engine=SimpleNamespace(get_unit_of_work=lambda: uow)
        ),
        _global_properties=SimpleNamespace(hosting=Hosting.SELF_HOSTED),
        _time_provider=_Time(days),
        _auth_token_stamper=SimpleNamespace(
            stamp_for_general_long=lambda _ref_id: SimpleNamespace(
                to_ext=lambda: _STAMPED
            )
        ),
    )


def _sign_up_with_invite(uow: _Uow, invite: Invite, email: str, days: float = 0) -> Any:
    use_case = _guest_use_case(InitCreateUserInviteUseCase, uow, days)
    context = SimpleNamespace(domain_context=_ctx(days))
    args = InitCreateUserInviteArgs(
        invite_external_id=invite.external_id,
        user_email_address=EmailAddress(email),
        user_name=UserName("Bob"),
        auth_password=SimpleNamespace(),  # type: ignore[arg-type]
        auth_password_repeat=SimpleNamespace(),  # type: ignore[arg-type]
    )
    with patch.object(
        init_create_user_invite, "CreateLocalUserService", _CreateLocalUserService
    ):
        return asyncio.run(use_case._execute(SimpleNamespace(), context, args))


class TestSignUpWithInvite:
    """Creating a user from an invite."""

    def test_creates_a_standard_user_and_uses_the_invite_up(self) -> None:
        """The invite is marked used by the new user."""
        invite = _invite("10", "bob@example.com")
        uow = _Uow([_user("1", UserRole.ADMIN)], [invite])

        result = _sign_up_with_invite(uow, invite, "bob@example.com")

        assert _CreateLocalUserService.created == [
            (UserRole.STANDARD, EmailAddress("bob@example.com"))
        ]
        assert result.auth_token_ext == _STAMPED
        [stored] = uow.invites.invites
        assert stored.used_by_user_ref_id == EntityId("50")

    def test_the_address_has_to_match_the_invite(self) -> None:
        """The invite is for one address."""
        invite = _invite("10", "bob@example.com")
        uow = _Uow([_user("1", UserRole.ADMIN)], [invite])

        with pytest.raises(InputValidationError, match="different email address"):
            _sign_up_with_invite(uow, invite, "mallory@example.com")

        assert _CreateLocalUserService.created == []
        assert uow.invites.invites[0].used_by_user_ref_id is None

    @pytest.mark.parametrize("state", ["used", "revoked", "expired"])
    def test_an_invite_that_is_not_pending_cannot_be_used(self, state: str) -> None:
        """Used, revoked and expired ones are refused, and nobody is created."""
        invite = _invite("10", "bob@example.com")
        days = 0.0
        if state == "used":
            invite = invite.mark_used(_ctx(), EntityId("5"))
        elif state == "revoked":
            invite = invite.mark_archived(_ctx(), JupiterArchivalReason.ADMIN)
        else:
            days = 31
        uow = _Uow([_user("1", UserRole.ADMIN)], [invite])

        with pytest.raises(InputValidationError):
            _sign_up_with_invite(uow, invite, "bob@example.com", days)

        assert _CreateLocalUserService.created == []


def _load_invite_for_sign_up(uow: _Uow, invite: Invite, days: float = 0) -> Any:
    use_case = _guest_use_case(InitLoadUserInviteUseCase, uow, days)
    # The inviter is found through the admin domain the invite sits under.
    uow.users.users.append(_user("1", UserRole.ADMIN, name="Ada"))
    return asyncio.run(
        use_case._execute(
            SimpleNamespace(),
            InitLoadUserInviteArgs(invite_external_id=invite.external_id),
        )
    )


class TestLoadInviteForSignUp:
    """What the page where an invite is taken up gets."""

    def test_gives_who_invited_and_the_address(self) -> None:
        """The page says who invited, and for which address."""
        invite = _invite("10", "bob@example.com")

        result = _load_invite_for_sign_up(_Uow([], [invite]), invite)

        assert result.status == InviteStatus.PENDING
        assert str(result.email_address) == "bob@example.com"
        assert str(result.invited_by_name) == "Ada"

    def test_gives_the_note_of_the_invite(self) -> None:
        """The note the admin left is for the one invited too."""
        with_note = _invite("10", "bob@example.com", note="Welcome, from the club")
        without_note = _invite("11", "eve@example.com")

        result = _load_invite_for_sign_up(
            _Uow([], [with_note, without_note]), with_note
        )
        result_without = _load_invite_for_sign_up(
            _Uow([], [with_note, without_note]), without_note
        )

        assert result.note == InviteNote("Welcome, from the club")
        assert result_without.note is None

    def test_gives_why_it_cannot_be_used(self) -> None:
        """The status says an expired invite is expired."""
        invite = _invite("10", "bob@example.com")

        result = _load_invite_for_sign_up(_Uow([], [invite]), invite, days=31)

        assert result.status == InviteStatus.EXPIRED


class TestFirstUser:
    """Creating the first user of an instance."""

    def _run(self, uow: _Uow) -> Any:
        use_case = _guest_use_case(InitCreateFirstUserUseCase, uow)
        context = SimpleNamespace(domain_context=_ctx())
        args = InitCreateFirstUserArgs(
            user_email_address=EmailAddress("ada@example.com"),
            user_name=UserName("Ada"),
            auth_password=SimpleNamespace(),  # type: ignore[arg-type]
            auth_password_repeat=SimpleNamespace(),  # type: ignore[arg-type]
        )
        with patch.object(
            init_create_first_user, "CreateLocalUserService", _CreateLocalUserService
        ):
            return asyncio.run(use_case._execute(SimpleNamespace(), context, args))

    def test_the_first_user_is_the_admin(self) -> None:
        """Nobody here yet, so this one is the admin."""
        self._run(_Uow([], []))

        assert _CreateLocalUserService.created == [
            (UserRole.ADMIN, EmailAddress("ada@example.com"))
        ]

    def test_it_is_closed_once_there_is_a_user(self) -> None:
        """After that, it is invites."""
        closed = _user("1").mark_archived(_ctx(), JupiterArchivalReason.USER)

        with pytest.raises(InputValidationError, match="first user"):
            self._run(_Uow([closed], []))

        assert _CreateLocalUserService.created == []


# Where each way of signing up is available


def _global_props(hosting: Hosting) -> Any:
    return SimpleNamespace(hosting=hosting)


def _allowed(use_case: Any, hosting: Hosting) -> bool:
    return JupiterGlobalProperties.allows(
        _global_props(hosting),  # type: ignore[arg-type]
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )


class TestWhereSigningUpIsAvailable:
    """Invites and the first user are for self-hosted, the open ways for hosted."""

    @pytest.mark.parametrize(
        "use_case",
        [
            InitCreateFirstUserUseCase,
            InitCreateUserInviteUseCase,
            InitLoadUserInviteUseCase,
        ],
    )
    def test_invite_ways_are_not_for_hosted(self, use_case: Any) -> None:
        """Hosted has open sign-up, and no admins of its own."""
        assert not _allowed(use_case, Hosting.HOSTED_GLOBAL)
        assert _allowed(use_case, Hosting.SELF_HOSTED)
        assert _allowed(use_case, Hosting.LOCAL)

    @pytest.mark.parametrize(
        "use_case",
        [
            InitCreateUserLocalUseCase,
            InitUseCase,
            InitCreateUserOrLoginGoogleUseCase,
            InitCreateUserOrLoginGoogleNativeUseCase,
            InitCreateUserOrLoginAppleUseCase,
            InitCreateUserOrLoginAppleNativeUseCase,
        ],
    )
    def test_open_ways_are_not_for_self_hosted(self, use_case: Any) -> None:
        """A self-hosted instance is not open to just anyone."""
        assert not _allowed(use_case, Hosting.SELF_HOSTED)
        assert _allowed(use_case, Hosting.HOSTED_GLOBAL)
        assert _allowed(use_case, Hosting.LOCAL)

    def test_a_use_case_that_is_not_allowed_says_so(self) -> None:
        """The WebAPI doesn't offer the ones it reports as not allowed."""
        use_case = _use_case(
            InitCreateUserLocalUseCase,
            _global_properties=SimpleNamespace(
                allows=lambda only, excluded: JupiterGlobalProperties.allows(
                    _global_props(Hosting.SELF_HOSTED),  # type: ignore[arg-type]
                    only,
                    excluded,
                )
            ),
        )

        assert not use_case.is_allowed_globally


class TestNeedsFirstUser:
    """Whether an instance is waiting for the user that sets it up."""

    def _needs(self, hosting: Hosting, users: list[User]) -> bool:
        service = CreateLocalUserService(
            SimpleNamespace(),  # type: ignore[arg-type]
            _global_props(hosting),
            SimpleNamespace(),  # type: ignore[arg-type]
        )
        return asyncio.run(service.needs_first_user(_Uow(users, [])))  # type: ignore[arg-type]

    @pytest.mark.parametrize("hosting", [Hosting.SELF_HOSTED, Hosting.LOCAL])
    def test_it_does_until_there_is_a_user(self, hosting: Hosting) -> None:
        """Self-hosted, and local in its stead, with nobody here yet."""
        assert self._needs(hosting, [])
        assert not self._needs(hosting, [_user("1")])

    def test_closed_accounts_count(self) -> None:
        """Closing the first account does not open the instance again."""
        closed = _user("1").mark_archived(_ctx(), JupiterArchivalReason.USER)

        assert not self._needs(Hosting.SELF_HOSTED, [closed])

    def test_hosted_never_does(self) -> None:
        """Anyone can sign up there."""
        assert not self._needs(Hosting.HOSTED_GLOBAL, [])
