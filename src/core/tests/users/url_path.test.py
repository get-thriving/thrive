"""Tests for the URL path value."""

import pytest
from jupiter.core.common.url_path import UrlPathDatabaseDecoder
from jupiter.framework.errors import InputValidationError


def test_a_path_from_the_root_of_a_site_is_accepted() -> None:
    """The path is kept as it is."""
    path = UrlPathDatabaseDecoder().from_raw_str(
        "/app/lifecycle/init/local/create-user"
    )

    assert str(path) == "/app/lifecycle/init/local/create-user"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "app/there",
        "//other.example.com/there",
        "https://other.example.com/",
        "/a b",
    ],
)
def test_anything_else_is_refused(raw: str) -> None:
    """A path is not empty, relative, the address of another site, or spaced."""
    with pytest.raises(InputValidationError):
        UrlPathDatabaseDecoder().from_raw_str(raw)
