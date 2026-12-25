"""Tests for linking a Google account after signing in with it in the app."""

import pytest
from jupiter.core.auth.service.auth_link_errors import AuthMethodAlreadyLinkedError
from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.use_case.link_google_native import (
    LinkGoogleNativeArgs,
    LinkGoogleNativeUseCase,
)
from jupiter.core.auth.testing.builders import (
    google_user_info,
    link_google,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.errors import InputValidationError

_ARGS = LinkGoogleNativeArgs(google_auth_code=GoogleAuthCode("the-app-code"))


async def test_the_users_google_account_is_linked(make_world: MakeWorld) -> None:
    """With the code from the app, which has no address to return to."""
    client = FakeGoogleOauthClient(google_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        await world.execute(LinkGoogleNativeUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)

    assert client.codes == [("the-app-code", None)]
    assert auth.google_subject_id == GoogleSubjectId("s-1")


async def test_a_second_google_account_is_refused(make_world: MakeWorld) -> None:
    """The first one stays."""
    client = FakeGoogleOauthClient(google_user_info(subject="s-2"))
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        first = await link_google(world, subject="s-1")

        with pytest.raises(AuthMethodAlreadyLinkedError):
            await world.execute(LinkGoogleNativeUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)

    assert auth == first


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(LinkGoogleNativeUseCase, _ARGS)
