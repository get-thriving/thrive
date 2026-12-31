"""Tests for the kind of an occasion."""

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.realm.realm import RealmDecodingError


def test_the_kinds_of_occasions() -> None:
    """Birthdays and a few others, stored by their value."""
    assert [kind.value for kind in OccasionKind] == [
        "birthday",
        "anniversary",
        "holiday",
        "other",
    ]
    assert all(stored_and_read_back(kind) == kind for kind in OccasionKind)


def test_an_unknown_kind_is_refused() -> None:
    """Not read as any of them."""
    with pytest.raises(RealmDecodingError):
        read(OccasionKind, "wake")
