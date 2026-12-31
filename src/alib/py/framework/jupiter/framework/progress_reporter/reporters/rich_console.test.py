"""Tests for the progress reporter for the console."""

import io

import pytest
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.progress_reporter.reporters.rich_console import (
    RichConsoleProgressReporter,
    RichConsoleProgressReporterFactory,
)
from jupiter.framework.testing.sample_builders import a_book
from rich.console import Console


def _console() -> tuple[Console, io.StringIO]:
    out = io.StringIO()
    return Console(file=out, width=100, force_terminal=False, color_system=None), out


async def test_a_command_prints_its_work_and_a_summary() -> None:
    """The prologue, the sections, each change, and the results."""
    console, out = _console()
    factory = RichConsoleProgressReporterFactory(console)

    with factory.envelope("shelve", add_prologue_and_epilogue=True):
        reporter = factory.new_reporter("user:1")
        async with reporter.section("Books"):
            async with reporter.section("Shelving"):
                await reporter.mark_created(a_book("1", "Dune"))
            await reporter.mark_updated(a_book("2", "Emma"))
            await reporter.mark_removed(a_book("3", "Ulysses"))

    printed = out.getvalue()
    assert "Running command shelve" in printed
    assert "Books // Shelving" in printed
    assert "Done with creating Book #1 Dune" in printed
    assert "Done with updating Book #2 Emma" in printed
    assert "Done with removing Book #3 Ulysses" in printed
    assert "Created:" in printed
    assert "Book => 1 in total" in printed
    assert "Updated:" in printed
    assert "Removed:" in printed


async def test_a_quiet_command_reports_nothing() -> None:
    """With no prologue, there is no streaming either."""
    console, out = _console()
    factory = RichConsoleProgressReporterFactory(console)

    with factory.envelope("quiet", add_prologue_and_epilogue=False):
        reporter = factory.new_reporter("user:1")
        await reporter.mark_created(a_book())

    assert isinstance(reporter, NoOpProgressReporter)
    assert out.getvalue() == ""


async def test_the_reporter_is_shared_and_keeps_what_changed() -> None:
    """Every call in a command reports to the one console reporter."""
    console, _ = _console()
    factory = RichConsoleProgressReporterFactory(console)

    with factory.envelope("shelve", add_prologue_and_epilogue=True):
        first = factory.new_reporter("a")
        second = factory.new_reporter("b")
        book = a_book()
        await first.mark_created(book)

    assert first is second
    assert isinstance(first, RichConsoleProgressReporter)
    assert first.created_entities == [book]
    assert first.updated_entities == []
    assert first.removed_entities == []


async def test_a_section_ends_even_when_its_work_fails() -> None:
    """The next section does not nest under a failed one."""
    console, out = _console()
    factory = RichConsoleProgressReporterFactory(console)

    with factory.envelope("shelve", add_prologue_and_epilogue=True):
        reporter = factory.new_reporter("user:1")
        with pytest.raises(RuntimeError):
            async with reporter.section("Failing"):
                raise RuntimeError("boom")
        async with reporter.section("Next"):
            pass

    assert "Failing // Next" not in out.getvalue()
