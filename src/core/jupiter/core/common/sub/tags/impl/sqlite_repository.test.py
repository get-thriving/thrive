"""Tests for the Sqlite repositories of tags."""

from jupiter.core.common.sub.tags.impl.sqlite_repository import (
    SqliteTagLinkRepository,
    SqliteTagRepository,
)
from jupiter.core.common.sub.tags.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands these out."""
    await repository_checks.repositories_are(
        sqlite_world, SqliteTagRepository, SqliteTagLinkRepository
    )


async def test_upserting_a_tag_twice_keeps_one(sqlite_world: World) -> None:
    """A tag is keyed by its name in the workspace."""
    await repository_checks.upserting_a_tag_twice_keeps_one(sqlite_world)


async def test_upserting_an_archived_tag_brings_it_back(sqlite_world: World) -> None:
    """Tagging with the name of an archived tag uses it again."""
    await repository_checks.upserting_an_archived_tag_brings_it_back(sqlite_world)


async def test_a_tag_link_is_keyed_by_its_owner(sqlite_world: World) -> None:
    """Upserting the link of an owner again changes its tags."""
    await repository_checks.a_tag_link_is_keyed_by_its_owner(sqlite_world)
