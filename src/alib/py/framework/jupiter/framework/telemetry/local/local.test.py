"""Tests for the local telemetry provider."""

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from jupiter.framework.telemetry.local.local import (
    LocalTelemetry,
    prepare_local_logging,
)
from rich.logging import RichHandler


@contextmanager
def _bare_root_logger() -> Iterator[logging.Logger]:
    # Logging is set up only on a root logger with no handlers, and pytest has
    # its own on it while a test runs, so they are put aside for the call.
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    root.handlers[:] = []
    try:
        yield root
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)


def _handlers_after(prepare: Callable[[], None]) -> tuple[list[type], int]:
    with _bare_root_logger() as root:
        prepare()
        return [type(h) for h in root.handlers], root.level


def test_logging_goes_to_the_console_from_info_up() -> None:
    """Without it nothing below a warning would be seen."""
    assert _handlers_after(prepare_local_logging) == ([RichHandler], logging.INFO)


def test_the_provider_prepares_local_logging() -> None:
    """The local provider reports to the console and nowhere else."""
    assert _handlers_after(LocalTelemetry().prepare) == ([RichHandler], logging.INFO)
