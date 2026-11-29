"""Decide the role of a user who is about to sign up."""

from jupiter.core.users.role import UserRole
from jupiter.core.users.root import UserRepository
from jupiter.framework.storage.repository import DomainUnitOfWork


class DecideNewUserRoleService:
    """Decide the role of a user who is about to sign up.

    The first user a deployment ever has is its admin, everyone after that is
    standard. Archived users count, so that closing the admin's account does not
    hand the role to whoever signs up next. Meant to run in the same
    transaction that creates the user.
    """

    async def do_it(self, uow: DomainUnitOfWork) -> UserRole:
        """Decide the role."""
        if await uow.get(UserRepository).has_any():
            return UserRole.STANDARD
        return UserRole.ADMIN
