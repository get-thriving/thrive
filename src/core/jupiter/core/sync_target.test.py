"""Tests for what a sync, a gen or a gc can look at."""

import pytest
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.codecs import stored, stored_and_read_back


@pytest.mark.parametrize("target", list(SyncTarget))
def test_goes_to_the_database_and_back(target: SyncTarget) -> None:
    """Each target is stored as its name."""
    assert stored(target) == target.value
    assert stored_and_read_back(target) is target


def test_the_names_are_kebab_case_and_distinct() -> None:
    """They are what the CLI and the API take."""
    values = [t.value for t in SyncTarget]

    assert len(set(values)) == len(values)
    assert all(v == v.lower() and " " not in v and "_" not in v for v in values)
