"""Tests for the hosting an instance really has."""

import pytest
from jupiter.core.config import effective_hosting
from jupiter.core.hosting import Hosting
from jupiter.core.universe import Universe

_THRIVE = Universe("thrive")
_DEV = Universe("dev")
_MINE = Universe("my-company")


def test_universe_says_how_it_is_hosted() -> None:
    """Thrive is hosted, dev is local, and any other is self-hosted."""
    assert _THRIVE.hosting == Hosting.HOSTED_GLOBAL
    assert _DEV.hosting == Hosting.LOCAL
    assert _MINE.hosting == Hosting.SELF_HOSTED


@pytest.mark.parametrize("configured", [None, ""])
@pytest.mark.parametrize("universe", [_THRIVE, _DEV, _MINE])
def test_nothing_set_is_what_the_universe_says(
    universe: Universe, configured: str | None
) -> None:
    """Without `HOSTING`, the universe decides, as it always did."""
    assert effective_hosting(universe, configured) == universe.hosting


@pytest.mark.parametrize("hosting", list(Hosting))
@pytest.mark.parametrize("universe", [_THRIVE, _DEV, _MINE])
def test_what_was_set_wins(universe: Universe, hosting: Hosting) -> None:
    """`HOSTING` makes a development instance behave as any of them."""
    assert effective_hosting(universe, hosting.value) == hosting


def test_something_that_is_not_a_hosting_is_refused() -> None:
    """A typo is an error, not a quiet fallback."""
    with pytest.raises(Exception, match="Invalid HOSTING 'hosted'"):
        effective_hosting(_DEV, "hosted")
