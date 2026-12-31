"""Tests for the Sqlite repository of notes."""

from jupiter.core.common.sub.notes.impl.sqlite_repository import SqliteNoteRepository
from jupiter.core.common.sub.notes.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteNoteRepository)


async def test_a_note_is_loaded_by_its_owner(sqlite_world: World) -> None:
    """Archived ones as asked: not at all, all of them, or for some reasons."""
    await repository_checks.a_note_is_loaded_by_its_owner(sqlite_world)


async def test_notes_are_found_in_a_collection_by_filters(sqlite_world: World) -> None:
    """By id, by the type of their owner, or by their owner."""
    await repository_checks.notes_are_found_in_a_collection_by_filters(sqlite_world)
