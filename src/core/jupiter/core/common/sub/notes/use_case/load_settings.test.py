"""Tests for loading the settings of notes."""

from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES
from jupiter.core.common.sub.notes.use_case.load_settings import (
    NoteLoadSettingsArgs,
    NoteLoadSettingsUseCase,
)
from jupiter.core.testing.world import World


async def test_the_settings_say_which_entities_can_have_notes(world: World) -> None:
    """In a stable order."""
    result = await world.execute(NoteLoadSettingsUseCase, NoteLoadSettingsArgs())

    assert result.allowed_note_owner_entity_types == sorted(ALLOWED_NOTE_OWNER_TYPES)
