"""Tests for the universe an instance runs in."""

import pytest
from jupiter.core.hosting import Hosting
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.core.universe import Universe
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["", "Thrive", "my universe", "a_b", "thrive!"])
def test_a_universe_is_lowercase_letters_digits_and_dashes(raw: str) -> None:
    """Nothing else, and never empty."""
    with pytest.raises(InputValidationError):
        Universe(raw)


@pytest.mark.parametrize(
    ("raw", "hosting", "thrive", "dev"),
    [
        ("thrive", Hosting.HOSTED_GLOBAL, True, False),
        ("dev", Hosting.LOCAL, False, True),
        ("acme-2", Hosting.SELF_HOSTED, False, False),
    ],
)
def test_a_universe_has_its_own_hosting(
    raw: str, hosting: Hosting, thrive: bool, dev: bool
) -> None:
    """Thrive is hosted, dev is local, any other is self-hosted."""
    universe = Universe(raw)

    assert universe.hosting == hosting
    assert universe.is_thrive() is thrive
    assert universe.is_dev() is dev
    assert str(universe) == raw


def test_a_universe_is_stored_as_its_name() -> None:
    """And read back the same."""
    assert stored_and_read_back(Universe("acme-2")) == Universe("acme-2")
    assert read(Universe, "dev") == Universe("dev")
