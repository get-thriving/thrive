"""Tests for linking an Apple account to the signed in user."""

import pytest
from jupiter.core.auth.service.auth_link_errors import (
    ProviderAccountLinkedElsewhereError,
)
from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.auth.sub.apple.root import AuthApple, AuthAppleNotFoundError
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.sub.apple.use_case.link_apple import (
    LinkAppleArgs,
    LinkAppleUseCase,
)
from jupiter.core.auth.testing.builders import (
    CALLBACK_URI,
    apple_user_info,
    link_apple,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.errors import InputValidationError

_USER_JSON = '{"name": {"firstName": "Ada", "lastName": "Lovelace"}}'
_ARGS = LinkAppleArgs(
    apple_auth_code=AppleAuthCode("the-code"),
    callback_uri=CALLBACK_URI,
    apple_user_json=_USER_JSON,
)


async def test_the_users_apple_account_is_linked(make_world: MakeWorld) -> None:
    """With the code Apple posted back, its address, and the name it sent."""
    client = FakeAppleOauthClient(apple_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        await world.execute(LinkAppleUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)

    assert client.codes == [("the-code", CALLBACK_URI, _USER_JSON)]
    assert auth.apple_subject_id == AppleSubjectId("s-1")


async def test_an_account_of_someone_else_is_refused(make_world: MakeWorld) -> None:
    """And nothing is linked."""
    client = FakeAppleOauthClient(apple_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await link_apple(world, bob, subject="s-1")

        with pytest.raises(ProviderAccountLinkedElsewhereError):
            await world.execute(LinkAppleUseCase, _ARGS)

        async with world.uow() as uow:
            with pytest.raises(AuthAppleNotFoundError):
                await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)


async def test_a_deployment_without_apple_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(LinkAppleUseCase, _ARGS)
