"""Tests for the Sqlite based person-circle link repository."""

from jupiter.core.apps.prm.impl.sqlite_repository import (
    SqlitePersonCircleLinkRepository,
)
from jupiter.core.apps.prm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repositories_are(
        sqlite_world, SqlitePersonCircleLinkRepository
    )


async def test_a_link_is_made_kept_and_removed(sqlite_world: World) -> None:
    """Once per person and circle."""
    await repository_checks.a_link_is_made_kept_and_removed(sqlite_world)


async def test_links_are_found_by_their_prm(sqlite_world: World) -> None:
    """One or several of them."""
    await repository_checks.links_are_found_by_their_prm(sqlite_world)
