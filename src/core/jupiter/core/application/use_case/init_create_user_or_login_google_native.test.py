"""Tests for signing up or in with Google in the app."""

import pytest
from jupiter.core.application.use_case.init_create_user_or_login_google_native import (
    InitCreateUserOrLoginGoogleNativeArgs,
    InitCreateUserOrLoginGoogleNativeUseCase,
)
from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.testing.builders import (
    google_user_info,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.hosting import Hosting
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.framework.errors import InputValidationError

_ARGS = InitCreateUserOrLoginGoogleNativeArgs(
    google_auth_code=GoogleAuthCode("a-code"),
)


async def test_the_code_signs_someone_new_up(make_world: MakeWorld) -> None:
    """Google says who they are, for the code."""
    client = FakeGoogleOauthClient(
        google_user_info(subject="bob-1", email="bob@example.com")
    )
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        result = await world.execute(
            InitCreateUserOrLoginGoogleNativeUseCase, _ARGS, as_user=AS_GUEST
        )
        token = world.verify_auth_token(result.auth_token_ext)

    assert result.new_user.email_address == EmailAddress("bob@example.com")
    assert token.user_ref_id == result.new_user.ref_id
    assert client.codes == [("a-code", None)]


async def test_the_same_account_signs_in_again(make_world: MakeWorld) -> None:
    """To the user it made the first time."""
    client = FakeGoogleOauthClient(
        google_user_info(subject="bob-1", email="bob@example.com")
    )
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        first = await world.execute(
            InitCreateUserOrLoginGoogleNativeUseCase, _ARGS, as_user=AS_GUEST
        )
        again = await world.execute(
            InitCreateUserOrLoginGoogleNativeUseCase, _ARGS, as_user=AS_GUEST
        )

    assert again.new_user.ref_id == first.new_user.ref_id


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """Before asking Google anything."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(
            InitCreateUserOrLoginGoogleNativeUseCase, _ARGS, as_user=AS_GUEST
        )


def test_is_not_offered_on_a_self_hosted_instance() -> None:
    """There the first user signs up, and then the invited ones."""
    assert InitCreateUserOrLoginGoogleNativeUseCase.get_excluded_globally() == [
        Hosting.SELF_HOSTED
    ]
