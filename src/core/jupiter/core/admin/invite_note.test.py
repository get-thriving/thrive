"""Tests for the note on an invite."""

import pytest
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_note_is_stored_and_read_back() -> None:
    """As its text, without spaces around it."""
    note = InviteNote("For the team")

    assert str(note) == "For the team"
    assert stored(note) == "For the team"
    assert stored_and_read_back(note) == note
    assert read(InviteNote, "  For the team ") == note


def test_a_note_has_at_most_500_characters() -> None:
    """500 is fine, 501 is too many."""
    assert len(str(InviteNote("x" * 500))) == 500
    with pytest.raises(InputValidationError):
        InviteNote("x" * 501)


def test_a_note_is_not_empty() -> None:
    """Not even once its spaces are gone."""
    with pytest.raises(InputValidationError):
        InviteNote("")
    with pytest.raises(InputValidationError):
        read(InviteNote, "   ")
