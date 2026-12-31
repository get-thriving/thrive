"""A unit of work that knows only which auth methods a user is linked to.

It stands in for storage in the tests of the services that look at the auth
methods. A test that needs more than this runs on a `World` instead.
"""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

from jupiter.core.users.root import UserNotFoundError, UserRepository
from jupiter.framework.storage.repository import EntityNotFoundError


def uow_with_auth_methods(
    linked: set[type[Any]], existing_user: Any | None = None
) -> MagicMock:
    """A user linked to the `linked` auth methods, found by email if given."""
    uow = MagicMock()

    def get_for(auth_cls: type[Any]) -> MagicMock:
        repo = MagicMock()
        if auth_cls in linked:
            repo.load_by_parent = AsyncMock(return_value=MagicMock())
        else:
            repo.load_by_parent = AsyncMock(side_effect=EntityNotFoundError())
        return repo

    user_repo = MagicMock()
    if existing_user is None:
        user_repo.load_by_email_address = AsyncMock(side_effect=UserNotFoundError())
    else:
        user_repo.load_by_email_address = AsyncMock(return_value=existing_user)

    uow.get_for = get_for
    uow.get = lambda repo_cls: user_repo if repo_cls is UserRepository else MagicMock()
    return uow
