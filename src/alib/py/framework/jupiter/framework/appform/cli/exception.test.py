"""Tests for the base of the CLI's exception handlers."""

import pytest
from jupiter.framework.appform.cli.exception import CliExceptionHandler
from jupiter.framework.testing.sample_app.shelf_jammed_cli_handler import (
    ShelfJammedCliHandler,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from rich.console import Console


def test_a_handler_keeps_the_properties_it_answers_under() -> None:
    """They are there for a handler that answers differently by app or service."""
    global_properties = SampleGlobalProperties()
    service_properties = SampleServiceProperties()

    handler = ShelfJammedCliHandler(global_properties, service_properties)

    assert handler._global_properties is global_properties
    assert handler._service_properties is service_properties


def test_a_handler_must_say_how_it_handles() -> None:
    """There is no default way."""
    with pytest.raises(TypeError, match="abstract"):
        CliExceptionHandler(  # type: ignore[abstract]
            SampleGlobalProperties(), SampleServiceProperties()
        )


def test_a_handler_answers_on_the_console(capsys: pytest.CaptureFixture[str]) -> None:
    """The sample app's handler says what happened, and stops."""
    handler = ShelfJammedCliHandler(SampleGlobalProperties(), SampleServiceProperties())

    with pytest.raises(SystemExit) as stopped:
        handler.handle(Console(), ShelfJammedError("shelf 3"))

    assert stopped.value.code == 3
    assert "The shelf is jammed: shelf 3" in capsys.readouterr().out
