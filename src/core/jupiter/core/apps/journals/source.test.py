"""Tests for where a journal comes from."""

from jupiter.core.apps.journals.source import JournalSource
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_only_a_journal_the_user_wrote_takes_their_changes() -> None:
    """A generated one follows the journal settings."""
    assert JournalSource.USER.allow_user_changes
    assert not JournalSource.GENERATED.allow_user_changes


def test_a_source_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(JournalSource.GENERATED) == JournalSource.GENERATED
    assert read(JournalSource, "user") == JournalSource.USER
