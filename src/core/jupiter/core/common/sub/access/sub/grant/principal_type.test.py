"""Tests for the kinds of principal an access grant is given to."""

from jupiter.core.common.sub.access.sub.grant.principal_type import PrincipalType
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_only_users_are_principals() -> None:
    """Groups and the like may come later."""
    assert list(PrincipalType) == [PrincipalType.USER]


def test_a_principal_type_is_stored_and_read_back() -> None:
    """As its value."""
    assert stored_and_read_back(PrincipalType.USER) == PrincipalType.USER
    assert read(PrincipalType, "user") == PrincipalType.USER
