"""Tests for a URL a person gives, such as a link on a task."""

import pytest
from jupiter.core.common.url import URL
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    "raw", ["https://example.com/a?b=c", "http://127.0.0.1:3000", "ftp://example.com"]
)
def test_goes_to_the_database_and_back(raw: str) -> None:
    """Stored as it was written."""
    url = read(URL, raw)

    assert stored(url) == raw
    assert stored_and_read_back(url) == url
    assert str(url) == raw


def test_is_read_without_the_spaces_around_it() -> None:
    """Pasted links often have them."""
    assert read(URL, "  https://example.com ") == URL("https://example.com")


@pytest.mark.parametrize(
    "raw",
    [
        "not a url",
        "example.com",
        "http://localhost:8000/callback",
        "javascript:alert(1)",
        "javascript://example.com/%0aalert(1)",
        "data:text/html,hi",
        "file:///etc/passwd",
    ],
)
def test_what_is_not_a_link_to_a_public_site_is_refused(raw: str) -> None:
    """No scripts, no local files, no hosts without a domain."""
    with pytest.raises(InputValidationError, match="Invalid URL"):
        read(URL, raw)


def test_is_ordered_by_its_text() -> None:
    """For lists of links."""
    assert URL("https://a.example.com") < URL("https://b.example.com")
    with pytest.raises(Exception, match="Cannot compare a URL"):
        assert URL("https://a.example.com") < "https://b.example.com"
