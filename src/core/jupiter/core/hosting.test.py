"""Tests for the kinds of hosting."""

import pytest
from jupiter.core.hosting import Hosting
from jupiter.core.testing.codecs import read, stored_and_read_back


@pytest.mark.parametrize("hosting", list(Hosting))
def test_a_hosting_is_its_value(hosting: Hosting) -> None:
    """As a string, and stored."""
    assert str(hosting) == hosting.value
    assert stored_and_read_back(hosting) == hosting
    assert read(Hosting, hosting.value) == hosting


def test_only_the_global_one_is_hosted_global() -> None:
    """Not a self-hosted nor a local one."""
    assert Hosting.HOSTED_GLOBAL.is_hosted_global
    assert not Hosting.SELF_HOSTED.is_hosted_global
    assert not Hosting.LOCAL.is_hosted_global
