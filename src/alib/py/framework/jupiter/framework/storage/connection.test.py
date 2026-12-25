"""Tests for the storage connection interface."""

import pytest
from jupiter.framework.storage.connection import Connection, ConnectionPrepareError


def test_a_connection_is_only_an_interface() -> None:
    """The storage engines implement it."""
    with pytest.raises(TypeError, match="abstract"):
        Connection()  # type: ignore[abstract]


def test_a_failure_to_prepare_is_an_error_of_its_own() -> None:
    """So the app forms can tell it from the rest."""
    assert issubclass(ConnectionPrepareError, Exception)
    assert not issubclass(ConnectionPrepareError, RuntimeError)
