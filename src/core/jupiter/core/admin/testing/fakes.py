"""Stand-ins for the storage and services of invites and signing up, with no database.

These serve the older tests, which build use cases by hand. New tests run on a
real database through the ``world`` fixture instead (ADR 0027).

Time is counted in days from the tests' time: an invite made on day 0 has expired
by day 30.
"""

from types import SimpleNamespace
from typing import Any, ClassVar

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite import Invite, InviteRepository
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.service.check_seats import CheckSeatsService
from jupiter.core.admin.use_case.create_invite import AdminCreateInviteUseCase
from jupiter.core.application.use_case.init_create_user_invite import (
    InitCreateUserInviteUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.hosting import Hosting
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.logged_in_context import make_mutation_context
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserNotFoundError, UserRepository
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_DAY_MINUTES = 24 * 60

# What the stamper double hands out, in place of a real auth token.
STAMPED = "stamped-by-the-test"


def on_day(days: float = 0) -> Timestamp:
    """The time ``days`` after the tests' time."""
    return DEFAULT_TEST_TIME.add_minutes(int(days * _DAY_MINUTES))


def ctx_on_day(days: float = 0) -> DomainContext:
    """A domain context ``days`` after the tests' time."""
    return make_domain_context(on_day(days))


def new_invite(
    ref_id: str = "10",
    email: str = "bob@example.com",
    note: str | None = None,
    invited_by: str = "1",
) -> Invite:
    """An invite made on day 0 by the user ``invited_by``, under their admin domain."""
    invite = Invite.new_invite(
        ctx_on_day(),
        admin_domain_ref_id=EntityId(f"d{invited_by}"),
        email_address=EmailAddress(email),
        note=InviteNote(note) if note else None,
    )
    return invite.assign_ref_id(EntityId(ref_id))


def invite_mutation_context(
    user: User, days: float = 0
) -> JupiterLoggedInMutationContext:
    """The context of a mutation by ``user``, ``days`` after the tests' time."""
    return make_mutation_context(user, ctx_on_day(days))


class FakeInviteRepository:
    """An invite repository over a list of invites, kept in ``invites``."""

    def __init__(self, invites: list[Invite]) -> None:
        """A repository over ``invites``."""
        self.invites = invites

    async def find_all_generic(self, allow_archived: bool = False) -> list[Invite]:
        """All the invites, archived ones only if allowed."""
        return [i for i in self.invites if allow_archived or not i.archived]

    async def load_by_id(
        self, ref_id: EntityId, allow_archived: bool = False
    ) -> Invite:
        """The invite with ``ref_id``."""
        for invite in self.invites:
            if invite.ref_id == ref_id:
                return invite
        raise KeyError(ref_id)

    async def load_by_external_id(  # type: ignore[explicit-any]
        self, external_id: Any, allow_archived: bool = False
    ) -> Invite:
        """The invite with ``external_id``, archived only if allowed."""
        for invite in self.invites:
            if invite.external_id == external_id and (
                allow_archived or not invite.archived
            ):
                return invite
        raise KeyError(external_id)

    async def create(self, invite: Invite) -> Invite:
        """Add ``invite``, giving it the next ref id from 100."""
        invite = invite.assign_ref_id(EntityId(str(100 + len(self.invites))))
        self.invites.append(invite)
        return invite

    async def save(self, invite: Invite) -> Invite:
        """Replace the invite with the same ref id as ``invite``."""
        self.invites = [
            invite if i.ref_id == invite.ref_id else i for i in self.invites
        ]
        return invite


class FakeAdminDomainRepository:
    """Every user has an admin domain, with the ref id `d` and theirs."""

    def __init__(self, users: list[User]) -> None:
        """The admin domains of ``users``."""
        self._users = users

    def _all(self) -> list[AdminDomain]:
        return [
            AdminDomain.new_admin_domain(ctx_on_day(), user.ref_id).assign_ref_id(
                EntityId(f"d{user.ref_id}")
            )
            for user in self._users
        ]

    async def load_by_parent(self, parent_ref_id: EntityId) -> AdminDomain:
        """The admin domain of the user ``parent_ref_id``."""
        for admin_domain in self._all():
            if admin_domain.user.ref_id == parent_ref_id:
                return admin_domain
        raise KeyError(parent_ref_id)

    async def load_by_id(
        self, ref_id: EntityId, allow_archived: bool = False
    ) -> AdminDomain:
        """The admin domain with ``ref_id``."""
        for admin_domain in self._all():
            if admin_domain.ref_id == ref_id:
                return admin_domain
        raise KeyError(ref_id)


class FakeInviteUserRepository:
    """A user repository over a list of users, kept in ``users``."""

    def __init__(self, users: list[User]) -> None:
        """A repository over ``users``."""
        self.users = users

    async def load_by_id(self, ref_id: EntityId, allow_archived: bool = False) -> User:
        """The user with ``ref_id``."""
        for user in self.users:
            if user.ref_id == ref_id:
                return user
        raise KeyError(ref_id)

    async def load_by_email_address(self, email_address: EmailAddress) -> User:
        """The user with ``email_address``, archived or not."""
        for user in self.users:
            if user.email_address == email_address:
                return user
        raise UserNotFoundError("no such user")

    async def has_any(self) -> bool:
        """Whether there is any user, archived or not."""
        return len(self.users) > 0


class FakeInvitesUow:
    """A unit of work over users, their admin domains and invites."""

    def __init__(self, users: list[User], invites: list[Invite]) -> None:
        """A unit of work with ``users`` and ``invites``."""
        self.users = FakeInviteUserRepository(users)
        self.admin_domains = FakeAdminDomainRepository(users)
        self.invites = FakeInviteRepository(invites)

    def get(self, repo_type: type) -> Any:  # type: ignore[explicit-any]
        """The repository of type ``repo_type``."""
        if repo_type is UserRepository:
            return self.users
        if repo_type is InviteRepository:
            return self.invites
        raise KeyError(repo_type)

    def get_for(self, entity_type: type) -> Any:  # type: ignore[explicit-any]
        """The repository for ``entity_type``."""
        if entity_type is Invite:
            return self.invites
        if entity_type is AdminDomain:
            return self.admin_domains
        if entity_type is User:
            return self.users
        raise KeyError(entity_type)

    async def __aenter__(self) -> "FakeInvitesUow":
        """Start the unit of work, which does nothing."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """End the unit of work, which does nothing."""
        return None


class DaysTimeProvider:
    """A time provider that is always ``days`` after the tests' time."""

    def __init__(self, days: float = 0) -> None:
        """A time provider at ``days``."""
        self._days = days

    def get_current_time(self) -> Timestamp:
        """The time it is at."""
        return on_day(self._days)


class RecordingCreateLocalUserService:
    """Stands in for the service that makes the user, and remembers who it made.

    The users made are kept on the class: call ``reset`` before each test.
    """

    created: ClassVar[list[tuple[UserRole, EmailAddress]]] = []

    def __init__(self, *args: Any) -> None:  # type: ignore[explicit-any]
        """Build it, ignoring what it is given."""

    @classmethod
    def reset(cls) -> None:
        """Forget the users made so far."""
        cls.created = []

    async def create_in_transaction(  # type: ignore[explicit-any]
        self,
        ctx: Any,
        uow: Any,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        password: Any,
        password_repeat: Any,
    ) -> User:
        """Remember the user, and give one with ref id 50 called Bob."""
        self.created.append((role, email_address))
        return local_user("50", role, name="Bob")

    async def needs_first_user(self, uow: Any) -> bool:  # type: ignore[explicit-any]
        """Whether there is nobody yet."""
        return not await uow.get(UserRepository).has_any()

    async def finish_after_commit(self, ctx: Any, user: User) -> None:  # type: ignore[explicit-any]
        """Do nothing after the commit."""
        return None


def guest_use_case(  # type: ignore[explicit-any]
    cls: Any, uow: FakeInvitesUow, days: float = 0
) -> Any:
    """A sign-up use case on a self-hosted instance over ``uow``, at ``days``."""
    the_use_case = object.__new__(cls)
    the_use_case._ports = SimpleNamespace(
        domain_storage_engine=SimpleNamespace(get_unit_of_work=lambda: uow)
    )
    the_use_case._global_properties = SimpleNamespace(hosting=Hosting.SELF_HOSTED)
    the_use_case._time_provider = DaysTimeProvider(days)
    the_use_case._auth_token_stamper = SimpleNamespace(
        stamp_for_general_long=lambda _ref_id: SimpleNamespace(to_ext=lambda: STAMPED)
    )
    return the_use_case


def let_seats_through(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the license have room for everyone, on a self-hosted instance.

    Seats have tests of their own. Call this from an autouse fixture.
    """

    async def has_room(*_args: Any, **_kwargs: Any) -> None:  # type: ignore[explicit-any]
        return None

    monkeypatch.setattr(CheckSeatsService, "check_can_invite", has_room)
    monkeypatch.setattr(CheckSeatsService, "check_can_sign_up_from_invite", has_room)
    properties = SimpleNamespace(hosting=Hosting.SELF_HOSTED)
    for cls in (AdminCreateInviteUseCase, InitCreateUserInviteUseCase):
        monkeypatch.setattr(cls, "_global_properties", properties, raising=False)
