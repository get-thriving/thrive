"""Tests for the errors of linking and unlinking ways to sign in."""

import pytest
from jupiter.core.auth.service.auth_link_errors import (
    AuthLinkError,
    AuthMethodAlreadyLinkedError,
    AuthMethodNotLinkedError,
    CannotRemoveLastAuthMethodError,
    ProviderAccountLinkedElsewhereError,
)


@pytest.mark.parametrize(
    "error",
    [
        AuthMethodAlreadyLinkedError,
        ProviderAccountLinkedElsewhereError,
        CannotRemoveLastAuthMethodError,
        AuthMethodNotLinkedError,
    ],
)
def test_each_is_one_the_user_can_fix(error: type[Exception]) -> None:
    """They are all caught as one, and shown to the user."""
    with pytest.raises(AuthLinkError, match="choose another"):
        raise error("choose another")
