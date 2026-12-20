"""Tests for the Postgres based doc and directory repositories."""

from jupiter.core.apps.docs.infra.postgres_repository import (
    PostgresDirRepository,
    PostgresDocRepository,
)
from jupiter.core.apps.docs.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world, PostgresDocRepository, PostgresDirRepository
    )


async def test_the_root_dir_is_the_one_without_a_parent(postgres_world: World) -> None:
    """Whatever other directories there are."""
    await repository_checks.the_root_dir_is_the_one_without_a_parent(postgres_world)


async def test_docs_are_found_by_their_directory(postgres_world: World) -> None:
    """Archived ones only when asked."""
    await repository_checks.docs_are_found_by_their_directory(postgres_world)


async def test_a_doc_is_made_once_per_idempotency_key(postgres_world: World) -> None:
    """Asking again gives back the one made the first time."""
    await repository_checks.a_doc_is_made_once_per_idempotency_key(postgres_world)
