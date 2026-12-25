"""Tests for the Sqlite based doc and directory repositories."""

from jupiter.core.apps.docs.infra.sqlite_repository import (
    SqliteDirRepository,
    SqliteDocRepository,
)
from jupiter.core.apps.docs.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world, SqliteDocRepository, SqliteDirRepository
    )


async def test_the_root_dir_is_the_one_without_a_parent(sqlite_world: World) -> None:
    """Whatever other directories there are."""
    await repository_checks.the_root_dir_is_the_one_without_a_parent(sqlite_world)


async def test_docs_are_found_by_their_directory(sqlite_world: World) -> None:
    """Archived ones only when asked."""
    await repository_checks.docs_are_found_by_their_directory(sqlite_world)


async def test_a_doc_is_made_once_per_idempotency_key(sqlite_world: World) -> None:
    """Asking again gives back the one made the first time."""
    await repository_checks.a_doc_is_made_once_per_idempotency_key(sqlite_world)
