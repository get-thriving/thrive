"""Tests for a URL Thrive calls itself back on, which may be on localhost."""

import pytest
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    "raw",
    [
        "https://app.example.com/callback",
        "http://localhost:8000/callback",
        "http://webapi:8004/hooks",
        "http://127.0.0.1:3000",
    ],
)
def test_goes_to_the_database_and_back(raw: str) -> None:
    """A public site, localhost, or a service's name on the local network."""
    url = read(SystemUrl, raw)

    assert stored(url) == raw
    assert stored_and_read_back(url) == url
    assert str(url) == raw


def test_is_read_without_the_spaces_around_it() -> None:
    """As configured in an env file."""
    assert read(SystemUrl, " http://localhost:8000 ") == SystemUrl(
        "http://localhost:8000"
    )


@pytest.mark.parametrize("raw", ["not a url", "localhost:8000", "javascript:alert(1)"])
def test_what_is_not_a_url_is_refused(raw: str) -> None:
    """It still needs a scheme and a host."""
    with pytest.raises(InputValidationError, match="Invalid system URL"):
        read(SystemUrl, raw)


def test_is_ordered_by_its_text() -> None:
    """Like a URL."""
    assert SystemUrl("http://a:1") < SystemUrl("http://b:1")
    with pytest.raises(Exception, match="Cannot compare a SystemUrl"):
        assert SystemUrl("http://a:1") < "http://b:1"
