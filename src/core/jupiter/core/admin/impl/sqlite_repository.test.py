"""Tests for the Sqlite based admin domain and invite repositories."""

from jupiter.core.admin.impl.sqlite_repository import (
    SqliteAdminDomainRepository,
    SqliteInviteRepository,
)
from jupiter.core.admin.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world, SqliteAdminDomainRepository, SqliteInviteRepository
    )


async def test_a_domain_is_loaded_by_its_user(sqlite_world: World) -> None:
    """Each user has one, and it is found from them."""
    await repository_checks.a_domain_is_loaded_by_its_user(sqlite_world)


async def test_an_invite_is_loaded_by_its_external_id(sqlite_world: World) -> None:
    """The id a link carries finds the invite."""
    await repository_checks.an_invite_is_loaded_by_its_external_id(sqlite_world)


async def test_an_unknown_external_id_is_not_found(sqlite_world: World) -> None:
    """A made-up link finds nothing."""
    await repository_checks.an_unknown_external_id_is_not_found(sqlite_world)


async def test_a_revoked_invite_is_found_only_when_asked(sqlite_world: World) -> None:
    """Archived invites hide unless the caller allows them."""
    await repository_checks.a_revoked_invite_is_found_only_when_asked(sqlite_world)
