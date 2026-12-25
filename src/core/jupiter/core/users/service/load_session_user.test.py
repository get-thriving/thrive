"""Tests for finding the user a guest call acts for."""

import pytest
from jupiter.core.config import JupiterGuestMutationContext
from jupiter.core.testing.world import World
from jupiter.core.users.service.load_session_user import LoadSessionUserService
from jupiter.framework.auth.auth_token import InvalidAuthTokenError


def _context(world: World, signed_in: bool) -> JupiterGuestMutationContext:
    return JupiterGuestMutationContext(
        auth_token=(
            world.verify_auth_token(world.auth_token_ext()) if signed_in else None
        ),
        domain_context=world.domain_context(),
    )


async def test_it_is_the_user_of_the_session(world: World) -> None:
    """Whom the token names."""
    async with world.uow() as uow:
        user = await LoadSessionUserService().do_it(uow, _context(world, True))

    assert user == await world.user()


async def test_a_call_without_a_session_is_refused(world: World) -> None:
    """As a call with a bad token would be: the user signs in again."""
    async with world.uow() as uow:
        with pytest.raises(InvalidAuthTokenError, match="Sign in"):
            await LoadSessionUserService().do_it(uow, _context(world, False))
