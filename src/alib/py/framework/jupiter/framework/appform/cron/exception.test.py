"""Tests for the base of the cron app form's exception handlers."""

import logging

import pytest
from jupiter.framework.testing.sample_app.shelf_jammed_cron_handler import (
    ShelfJammedCronHandler,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)


def test_a_handled_exception_is_logged_as_an_error_with_its_trace(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A cron has nobody to answer, so it logs, and the log reaches error tracking."""
    handler = ShelfJammedCronHandler(
        SampleGlobalProperties(), SampleServiceProperties(), ShelfJammedError
    )
    error = ShelfJammedError("shelf 3")

    with caplog.at_level(logging.ERROR):
        handler.handle(error)

    [record] = caplog.records
    assert record.levelno == logging.ERROR
    assert record.getMessage() == "Cron exception ShelfJammedError: shelf 3"
    assert record.exc_info is not None
    assert record.exc_info[1] is error
