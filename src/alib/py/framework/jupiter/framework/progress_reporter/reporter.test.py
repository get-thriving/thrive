"""Tests for what a progress reporter and its factory must do."""

from jupiter.framework.progress_reporter.reporter import (
    ProgressReporter,
    ProgressReporterFactory,
)


def test_a_reporter_reports_sections_and_entities_and_keeps_them() -> None:
    """What was made, changed and removed, as it goes and after."""
    assert ProgressReporter.__abstractmethods__ == {
        "section",
        "mark_created",
        "mark_updated",
        "mark_removed",
        "created_entities",
        "updated_entities",
        "removed_entities",
    }


def test_a_factory_makes_reporters_and_wraps_commands() -> None:
    """A reporter per context, and an envelope per command."""
    assert ProgressReporterFactory.__abstractmethods__ == {"envelope", "new_reporter"}
