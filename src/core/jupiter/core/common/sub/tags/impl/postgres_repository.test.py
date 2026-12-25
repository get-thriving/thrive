"""Tests for the Postgres repositories of tags."""

from jupiter.core.common.sub.tags.impl.postgres_repository import (
    PostgresTagLinkRepository,
    PostgresTagRepository,
)
from jupiter.core.common.sub.tags.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands these out."""
    await repository_checks.repositories_are(
        postgres_world, PostgresTagRepository, PostgresTagLinkRepository
    )


async def test_upserting_a_tag_twice_keeps_one(postgres_world: World) -> None:
    """A tag is keyed by its name in the workspace."""
    await repository_checks.upserting_a_tag_twice_keeps_one(postgres_world)


async def test_upserting_an_archived_tag_brings_it_back(postgres_world: World) -> None:
    """Tagging with the name of an archived tag uses it again."""
    await repository_checks.upserting_an_archived_tag_brings_it_back(postgres_world)


async def test_a_tag_link_is_keyed_by_its_owner(postgres_world: World) -> None:
    """Upserting the link of an owner again changes its tags."""
    await repository_checks.a_tag_link_is_keyed_by_its_owner(postgres_world)
