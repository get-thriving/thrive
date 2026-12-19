"""Tests for normalising database urls for async engines."""

import pytest
from jupiter.framework.sqlalchemy_async_url import normalized_async_sqlalchemy_db_url


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("sqlite:///some/file.db", "sqlite+aiosqlite:///some/file.db"),
        ("sqlite+pysqlite:///f.db", "sqlite+aiosqlite:///f.db"),
        ("sqlite+aiosqlite:///f.db", "sqlite+aiosqlite:///f.db"),
    ],
)
def test_the_scheme_is_replaced(raw: str, expected: str) -> None:
    """Whatever scheme came in, the async one goes out."""
    assert (
        normalized_async_sqlalchemy_db_url(
            raw, async_engine_scheme="sqlite+aiosqlite", label="Main"
        )
        == expected
    )


def test_only_the_first_separator_counts() -> None:
    """A url inside the rest is left alone."""
    assert (
        normalized_async_sqlalchemy_db_url(
            "a://b?next=c://d", async_engine_scheme="x", label="Main"
        )
        == "x://b?next=c://d"
    )


@pytest.mark.parametrize("raw", [None, ""])
def test_a_missing_url_is_an_error_naming_the_database(raw: str | None) -> None:
    """The label says which database is missing."""
    with pytest.raises(ValueError, match="Events database URL is missing"):
        normalized_async_sqlalchemy_db_url(raw, async_engine_scheme="x", label="Events")


def test_a_url_with_no_scheme_is_an_error() -> None:
    """A bare path is not a url."""
    with pytest.raises(ValueError, match="must contain"):
        normalized_async_sqlalchemy_db_url(
            "/some/file.db", async_engine_scheme="x", label="Main"
        )
