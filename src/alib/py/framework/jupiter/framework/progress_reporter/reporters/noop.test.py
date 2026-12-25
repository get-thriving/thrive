"""Tests for the progress reporter that shows nothing."""

from jupiter.framework.progress_reporter.reporters.noop import (
    NoOpProgressReporter,
    NoOpProgressReporterFactory,
)
from jupiter.framework.testing.sample_builders import a_book


async def test_it_still_keeps_what_changed() -> None:
    """Use cases read back what they created, updated and removed."""
    reporter = NoOpProgressReporterFactory().new_reporter("user:1")
    created, updated, removed = a_book("1"), a_book("2"), a_book("3")

    async with reporter.section("Work"):
        await reporter.mark_created(created)
        await reporter.mark_updated(updated)
        await reporter.mark_removed(removed)

    assert isinstance(reporter, NoOpProgressReporter)
    assert list(reporter.created_entities) == [created]
    assert list(reporter.updated_entities) == [updated]
    assert list(reporter.removed_entities) == [removed]


def test_each_reporter_is_new() -> None:
    """Reporters are not shared between calls."""
    factory = NoOpProgressReporterFactory()

    assert factory.new_reporter("a") is not factory.new_reporter("a")
    with factory.envelope("command", add_prologue_and_epilogue=True):
        pass
