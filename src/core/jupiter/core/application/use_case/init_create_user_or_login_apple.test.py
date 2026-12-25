"""Tests for signing up or in with Apple, back from its page."""

import pytest
from jupiter.core.application.use_case.init_create_user_or_login_apple import (
    InitCreateUserOrLoginAppleArgs,
    InitCreateUserOrLoginAppleUseCase,
)
from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.auth.testing.builders import (
    apple_user_info,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.hosting import Hosting
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.framework.errors import InputValidationError

_CALLBACK = SystemUrl("https://app.example.com/app/lifecycle/init/apple/ready")
_ARGS = InitCreateUserOrLoginAppleArgs(
    apple_auth_code=AppleAuthCode("a-code"),
    callback_uri=_CALLBACK,
    apple_user_json='{"name": {"firstName": "Bob"}}',
)


async def test_the_code_signs_someone_new_up(make_world: MakeWorld) -> None:
    """Apple says who they are, with the name it sends only once."""
    client = FakeAppleOauthClient(
        apple_user_info(subject="bob-1", email="bob@example.com")
    )
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        result = await world.execute(
            InitCreateUserOrLoginAppleUseCase, _ARGS, as_user=AS_GUEST
        )
        token = world.verify_auth_token(result.auth_token_ext)

    assert result.new_user.email_address == EmailAddress("bob@example.com")
    assert token.user_ref_id == result.new_user.ref_id
    assert client.codes == [("a-code", _CALLBACK, '{"name": {"firstName": "Bob"}}')]


async def test_the_same_account_signs_in_again(make_world: MakeWorld) -> None:
    """To the user it made the first time."""
    client = FakeAppleOauthClient(
        apple_user_info(subject="bob-1", email="bob@example.com")
    )
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        first = await world.execute(
            InitCreateUserOrLoginAppleUseCase, _ARGS, as_user=AS_GUEST
        )
        again = await world.execute(
            InitCreateUserOrLoginAppleUseCase, _ARGS, as_user=AS_GUEST
        )

    assert again.new_user.ref_id == first.new_user.ref_id


async def test_a_deployment_without_apple_refuses(world: World) -> None:
    """Before asking Apple anything."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(InitCreateUserOrLoginAppleUseCase, _ARGS, as_user=AS_GUEST)


def test_is_not_offered_on_a_self_hosted_instance() -> None:
    """There the first user signs up, and then the invited ones."""
    assert InitCreateUserOrLoginAppleUseCase.get_excluded_globally() == [
        Hosting.SELF_HOSTED
    ]
