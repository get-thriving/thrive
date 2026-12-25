"""Tests for the Postgres repository of notes."""

from jupiter.core.common.sub.notes.impl.postgres_repository import (
    PostgresNoteRepository,
)
from jupiter.core.common.sub.notes.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresNoteRepository)


async def test_a_note_is_loaded_by_its_owner(postgres_world: World) -> None:
    """Archived ones as asked: not at all, all of them, or for some reasons."""
    await repository_checks.a_note_is_loaded_by_its_owner(postgres_world)


async def test_notes_are_found_in_a_collection_by_filters(
    postgres_world: World,
) -> None:
    """By id, by the type of their owner, or by their owner."""
    await repository_checks.notes_are_found_in_a_collection_by_filters(postgres_world)
