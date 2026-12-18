"""Tests for deciding the role of a new user, against a real SQLite user table."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import cast

import jupiter.core
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.core.users.service.decide_new_user_role import DecideNewUserRoleService
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine

_CTX = DomainContext(
    trace_id=TraceId.new(),
    mutation_id=MutationId.new(),
    event_source="test",
    action_timestamp=Timestamp.from_unix_timestamp(1_700_000_000),
    _context_str="test",
)


@asynccontextmanager
async def _repo_and_uow() -> (
    AsyncIterator[tuple[SqliteUserRepository, DomainUnitOfWork]]
):
    """A real user repository over an empty in-memory SQLite database."""
    engine = create_async_engine("sqlite+aiosqlite://")
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        repo = SqliteUserRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: repo if repo_type is UserRepository else None
            ),
        )
        yield repo, uow
    await engine.dispose()


def _user(role: UserRole, email: str) -> User:
    return User.new_standard_user_local(
        ctx=_CTX,
        role=role,
        email_address=EmailAddress(email),
        name=UserName("Ada"),
        feature_flag_controls=UserFeatureFlagsControls(controls={}),
        feature_flags={},
        verified=True,
    )


def test_first_user_is_admin() -> None:
    """With no users at all, the new user is the admin."""

    async def go() -> UserRole:
        async with _repo_and_uow() as (_, uow):
            return await DecideNewUserRoleService().do_it(uow)

    assert asyncio.run(go()) == UserRole.ADMIN


def test_later_users_are_standard() -> None:
    """Once there is a user, the next one is standard."""

    async def go() -> UserRole:
        async with _repo_and_uow() as (repo, uow):
            await repo.create(_user(UserRole.ADMIN, "ada@example.com"))
            return await DecideNewUserRoleService().do_it(uow)

    assert asyncio.run(go()) == UserRole.STANDARD


def test_archived_users_still_count() -> None:
    """A wiped admin does not hand the role to the next sign-up."""

    async def go() -> UserRole:
        async with _repo_and_uow() as (repo, uow):
            admin = await repo.create(_user(UserRole.ADMIN, "ada@example.com"))
            await repo.save(admin.mark_archived(_CTX, JupiterArchivalReason.USER))
            return await DecideNewUserRoleService().do_it(uow)

    assert asyncio.run(go()) == UserRole.STANDARD
