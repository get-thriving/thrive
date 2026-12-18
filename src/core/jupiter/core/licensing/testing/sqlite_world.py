"""A real SQLite database with the repositories licensing needs, for its tests.

The older licensing tests run their use cases and services by hand against it,
in memory and fresh for each test, so that the queries that find, replace and
count licenses are the ones that ship. New tests use the ``world`` fixture
instead (ADR 0027).

Time is ``NOW``, and ``days`` counts from it.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, TypeVar, cast

import jupiter.core
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.impl.sqlite_repository import (
    SqliteAdminDomainRepository,
    SqliteInviteRepository,
)
from jupiter.core.admin.invite import Invite
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    build_trusted_public_keys,
)
from jupiter.core.env import Env
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork, EntityNotFoundError
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine

NOW = Timestamp.from_unix_timestamp(1_800_000_000)


def days(days: float, from_time: Timestamp = NOW) -> Timestamp:
    """The time this many days from the given time, which can be negative."""
    return from_time.add_minutes(int(days * 24 * 60))


def context_at(at: Timestamp) -> DomainContext:
    """A domain context at ``at``."""
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


@dataclass
class LicensingWorld:
    """A database with the repositories licensing needs."""

    uow: DomainUnitOfWork
    users: SqliteUserRepository
    domains: SqliteLicenseDomainRepository
    licenses: SqliteLicenseRepository
    admin_domains: SqliteAdminDomainRepository
    invites: SqliteInviteRepository
    _serial: int = 0

    async def user(
        self,
        created_days_ago: float,
        *,
        archived: bool = False,
        app_store_review: bool = False,
    ) -> User:
        """A user, who signed up some days before the test's now, with a domain."""
        self._serial += 1
        ctx = context_at(days(-created_days_ago))
        if app_store_review:
            user = User.new_app_store_review_user(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
            )
        else:
            user = User.new_standard_user_local(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
                feature_flags={},
                verified=True,
            )
        user = await self.users.create(user)
        await self.domains.create(
            LicenseDomain.new_license_domain(ctx=ctx, user_ref_id=user.ref_id)
        )
        if archived:
            user = await self.users.save(
                user.mark_archived(context_at(NOW), JupiterArchivalReason.USER)
            )
        return user

    async def license(
        self,
        owner: User,
        *,
        holder_kind: LicenseHolderKind = LicenseHolderKind.INSTANCE,
        starts_days: float = -10,
        ends_days: float = 355,
        grace_days: int = 30,
        seats: int = 5,
        installed_days_ago: float = 10,
        licensee: str | None = "The Smiths",
    ) -> License:
        """Install a license under the owner's license domain."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        hosted = holder_kind == LicenseHolderKind.USER
        return await self.licenses.create(
            License.new_license(
                ctx=context_at(days(-installed_days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
                channel=(
                    LicenseChannel.HOSTED if hosted else LicenseChannel.SELF_HOSTED
                ),
                source=LicenseSource.MANUAL,
                seats=LicenseSeats(seats),
                starts_at=days(starts_days),
                ends_at=days(ends_days),
                grace_days=LicenseGraceDays(grace_days),
                token=LicenseTokenText("header.payload.signature"),
                jti=LicenseJti.new_jti(),
                kid=LicenseKid("dev-1"),
                licensee_name=None if licensee is None else LicenseeName(licensee),
                licensee_email=None,
            )
        )

    async def initial(
        self, owner: User, holder_kind: LicenseHolderKind, days_ago: float
    ) -> License:
        """Give the owner's license domain the license it starts with."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        return await self.licenses.create(
            License.new_initial_license(
                ctx=context_at(days(-days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
            )
        )

    async def invite(
        self, owner: User, email: str, *, invited_days_ago: float = 1
    ) -> Invite:
        """A pending invite, from the owner, who becomes an admin here."""
        try:
            domain = await self.admin_domains.load_by_parent(owner.ref_id)
        except EntityNotFoundError:
            domain = await self.admin_domains.create(
                AdminDomain.new_admin_domain(
                    ctx=context_at(days(-invited_days_ago)), user_ref_id=owner.ref_id
                )
            )
        return await self.invites.create(
            Invite.new_invite(
                ctx=context_at(days(-invited_days_ago)),
                admin_domain_ref_id=domain.ref_id,
                email_address=EmailAddress(email),
                note=None,
            )
        )

    async def supersede(self, lic: License) -> License:
        """Mark a license as superseded."""
        return await self.licenses.save(lic.supersede(context_at(NOW)))

    async def revoke(self, lic: License) -> License:
        """Mark a license as revoked."""
        return await self.licenses.save(lic.revoke(context_at(NOW)))


@asynccontextmanager
async def licensing_world() -> AsyncIterator[LicensingWorld]:
    """A fresh in-memory database, with the repositories licensing needs."""
    # As the engines that ship do, so that events with timestamps can be stored.
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        json_serializer=lambda *a, **kw: json.dumps(to_jsonable_python(*a, **kw)),
    )
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        users = SqliteUserRepository(registry, connection, metadata)
        domains = SqliteLicenseDomainRepository(registry, connection, metadata)
        licenses = SqliteLicenseRepository(registry, connection, metadata)
        admin_domains = SqliteAdminDomainRepository(registry, connection, metadata)
        invites = SqliteInviteRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        by_type: dict[Any, Any] = {
            UserRepository: users,
            LicenseRepository: licenses,
        }
        by_entity: dict[Any, Any] = {
            LicenseDomain: domains,
            AdminDomain: admin_domains,
            Invite: invites,
            License: licenses,
            User: users,
        }
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: by_type[repo_type],
                get_for=lambda entity_type: by_entity[entity_type],
            ),
        )
        yield LicensingWorld(uow, users, domains, licenses, admin_domains, invites)
    await engine.dispose()


_T = TypeVar("_T")

# What the machine signs with in these tests, made up for them.
SIGNING_KEY = LicenseSigningKey(
    kid=LicenseKid("dev-1"), private_key=LicensePrivateKey.generate()
)


def licensing_use_case(
    cls: Any,
    hosting: Hosting = Hosting.SELF_HOSTED,
    key: LicenseSigningKey | None = SIGNING_KEY,
) -> Any:
    """A ``cls`` with only global properties and a clock at ``NOW``.

    It signs licenses with ``key``, and trusts it and the development keys.
    """
    the_use_case = object.__new__(cls)
    the_use_case._global_properties = SimpleNamespace(
        env=Env.LOCAL,
        hosting=hosting,
        license_signing_key=key,
        trusted_public_keys=build_trusted_public_keys(Env.LOCAL, key),
    )
    the_use_case._time_provider = SimpleNamespace(get_current_time=lambda: NOW)
    return the_use_case


def licensing_mutation_context(user: User) -> JupiterLoggedInMutationContext:
    """The context of a mutation by ``user`` at ``NOW``."""
    return JupiterLoggedInMutationContext(
        domain_context=context_at(NOW),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def run_in_licensing_world(scenario: Callable[[LicensingWorld], Awaitable[_T]]) -> _T:
    """Run ``scenario`` in a fresh licensing world, and give what it gives."""

    async def go() -> _T:
        async with licensing_world() as the_world:
            return await scenario(the_world)

    return asyncio.run(go())


def self_hosted_claims(
    *,
    seats: int = 10,
    starts_days: float = 0,
    ends_days: float = 365,
    grace_days: int = 30,
) -> LicenseClaims:
    """The claims of a license for an instance, from ``NOW``, by days."""
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.SELF_HOSTED,
        holder_kind=LicenseHolderKind.INSTANCE,
        holder_user_ref_id=None,
        seats=LicenseSeats(seats),
        starts_at=days(starts_days),
        ends_at=days(ends_days),
        grace_days=LicenseGraceDays(grace_days),
        licensee_name=LicenseeName("The Smiths"),
        licensee_email=EmailAddress("smith@example.com"),
    )


def signed_token(
    claims: LicenseClaims, key: LicenseSigningKey = SIGNING_KEY
) -> LicenseTokenText:
    """``claims`` signed with ``key``."""
    return LicenseTokenText.from_claims(claims, key)
