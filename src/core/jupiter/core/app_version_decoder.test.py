"""Tests for the codecs of an app version."""

import pytest
from jupiter.core.app import AppVersion
from jupiter.core.app_version_decoder import (
    AppVersionDatabaseDecoder,
    AppVersionDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError


def test_stores_the_version_as_text() -> None:
    """`x.y.z`."""
    assert AppVersionDatabaseEncoder().encode(AppVersion("1.2.3")) == "1.2.3"


def test_reads_a_version() -> None:
    """`x.y.z`."""
    assert AppVersionDatabaseDecoder().decode("1.2.3") == AppVersion("1.2.3")


def test_reads_a_version_without_the_spaces_around_it() -> None:
    """The stripped text is the version, not the raw one."""
    assert AppVersionDatabaseDecoder().decode(" 1.2.3\n") == AppVersion("1.2.3")


@pytest.mark.parametrize("raw", ["", "1.2", "1.2.3.4", "1.2.x", "a.b.c"])
def test_refuses_what_is_not_a_version(raw: str) -> None:
    """Three numbers, with dots between."""
    with pytest.raises(InputValidationError, match="Expected a version"):
        AppVersionDatabaseDecoder().decode(raw)
