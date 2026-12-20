"""Tests for how journals are generated."""

import pytest
from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.testing.codecs import read, stored_and_read_back

_BOTH = JournalGenerationApproach.BOTH_JOURNAL_AND_TASK
_ONLY = JournalGenerationApproach.ONLY_JOURNAL
_NONE = JournalGenerationApproach.NONE


@pytest.mark.parametrize(
    ("approach", "nothing", "journal", "task"),
    [
        (_BOTH, False, True, True),
        (_ONLY, False, True, False),
        (_NONE, True, False, False),
    ],
)
def test_an_approach_says_what_is_generated(
    approach: JournalGenerationApproach, nothing: bool, journal: bool, task: bool
) -> None:
    """A journal, a writing task for it, or nothing at all."""
    assert approach.should_do_nothing is nothing
    assert approach.should_generate_a_journal is journal
    assert approach.should_not_generate_a_journal is not journal
    assert approach.should_generate_a_writing_task is task
    assert approach.should_not_generate_a_writing_task is not task


def test_an_approach_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(_ONLY) == _ONLY
    assert read(JournalGenerationApproach, "both-journal-and-task") == _BOTH
