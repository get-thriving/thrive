"""Tests for the Postgres based person-circle link repository."""

from jupiter.core.apps.prm.impl.postgres_repository import (
    PostgresPersonCircleLinkRepository,
)
from jupiter.core.apps.prm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repositories_are(
        postgres_world, PostgresPersonCircleLinkRepository
    )


async def test_a_link_is_made_kept_and_removed(postgres_world: World) -> None:
    """Once per person and circle."""
    await repository_checks.a_link_is_made_kept_and_removed(postgres_world)


async def test_links_are_found_by_their_prm(postgres_world: World) -> None:
    """One or several of them."""
    await repository_checks.links_are_found_by_their_prm(postgres_world)
