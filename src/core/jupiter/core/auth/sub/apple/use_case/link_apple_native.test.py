"""Tests for linking an Apple account after signing in with it in the app."""

import pytest
from jupiter.core.auth.service.auth_link_errors import AuthMethodAlreadyLinkedError
from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.sub.apple.use_case.link_apple_native import (
    LinkAppleNativeArgs,
    LinkAppleNativeUseCase,
)
from jupiter.core.auth.testing.builders import (
    apple_user_info,
    link_apple,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_apple_oauth_client import FakeAppleOauthClient
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.errors import InputValidationError

_ARGS = LinkAppleNativeArgs(
    apple_auth_code=AppleAuthCode("the-app-code"), apple_user_json=None
)


async def test_the_users_apple_account_is_linked(make_world: MakeWorld) -> None:
    """With the code from the app, which has no address to return to."""
    client = FakeAppleOauthClient(apple_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        await world.execute(LinkAppleNativeUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)

    assert client.codes == [("the-app-code", None, None)]
    assert auth.apple_subject_id == AppleSubjectId("s-1")


async def test_a_second_apple_account_is_refused(make_world: MakeWorld) -> None:
    """The first one stays."""
    client = FakeAppleOauthClient(apple_user_info(subject="s-2"))
    async with make_world(
        global_properties=oauth_properties(), apple_oauth_client=client
    ) as world:
        first = await link_apple(world, subject="s-1")

        with pytest.raises(AuthMethodAlreadyLinkedError):
            await world.execute(LinkAppleNativeUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthApple).load_by_parent(world.user_ref_id)

    assert auth == first


async def test_a_deployment_without_apple_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(LinkAppleNativeUseCase, _ARGS)
