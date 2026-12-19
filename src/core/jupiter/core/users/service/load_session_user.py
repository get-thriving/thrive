"""The user a guest call acts for, as its session says."""

from jupiter.core.config import JupiterGuestMutationContext
from jupiter.core.users.root import User
from jupiter.framework.auth.auth_token import InvalidAuthTokenError
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadSessionUserService:
    """Loads the user whose session a guest call carries.

    Signing up is done as a guest: the user has no workspace yet, so the logged
    in use cases are closed to them. The steps after it (verifying the email
    address, creating the workspace) are still the user's alone, so they go by
    the token sign up gave them, never by a user id the caller names.
    """

    async def do_it(
        self, uow: DomainUnitOfWork, context: JupiterGuestMutationContext
    ) -> User:
        """The user of the session, or a refusal for a call without one."""
        if context.auth_token is None:
            raise InvalidAuthTokenError("Sign in first")
        return await uow.get_for(User).load_by_id(context.auth_token.user_ref_id)
