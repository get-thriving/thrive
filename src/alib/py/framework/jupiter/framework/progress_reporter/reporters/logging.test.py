"""Tests for the progress reporter that logs."""

import logging

import pytest
from jupiter.framework.progress_reporter.reporters.logging import (
    LoggingProgressReporter,
    LoggingProgressReporterFactory,
)
from jupiter.framework.testing.sample_builders import a_book

_LOGGER = "jupiter.framework.progress_reporter.reporters.logging"


async def test_each_change_is_a_log_line(caplog: pytest.LogCaptureFixture) -> None:
    """Sections nest, and each change names the entity."""
    reporter = LoggingProgressReporter()

    with caplog.at_level(logging.INFO, logger=_LOGGER):
        async with reporter.section("Books"):
            async with reporter.section("Shelving"):
                await reporter.mark_created(a_book("1", "Dune"))
            await reporter.mark_updated(a_book("2", "Emma"))
            await reporter.mark_removed(a_book("3", "Ulysses"))

    assert [r.getMessage() for r in caplog.records] == [
        "[section] Books",
        "[section] Books // Shelving",
        "[created] Book 1 Dune",
        "[updated] Book 2 Emma",
        "[removed] Book 3 Ulysses",
    ]
    assert [b.name.the_name for b in reporter.created_entities] == ["Dune"]
    assert [b.name.the_name for b in reporter.updated_entities] == ["Emma"]
    assert [b.name.the_name for b in reporter.removed_entities] == ["Ulysses"]


async def test_a_section_ends_even_when_its_work_fails(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The next section does not nest under a failed one."""
    reporter = LoggingProgressReporter()

    with pytest.raises(RuntimeError):
        async with reporter.section("Failing"):
            raise RuntimeError("boom")
    with caplog.at_level(logging.INFO, logger=_LOGGER):
        async with reporter.section("Next"):
            pass

    assert [r.getMessage() for r in caplog.records] == ["[section] Next"]


def test_the_envelope_logs_the_command_when_asked(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A prologue and an epilogue frame the command, or nothing does."""
    factory = LoggingProgressReporterFactory()

    with caplog.at_level(logging.INFO, logger=_LOGGER):
        with factory.envelope("shelve", add_prologue_and_epilogue=True):
            pass
        with factory.envelope("quiet", add_prologue_and_epilogue=False):
            pass

    assert [r.getMessage() for r in caplog.records] == [
        "Running command shelve",
        "Command shelve finished",
    ]
    assert isinstance(factory.new_reporter("x"), LoggingProgressReporter)
