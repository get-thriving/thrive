"""Tests for linking a Google account to the signed in user."""

import pytest
from jupiter.core.auth.service.auth_link_errors import (
    ProviderAccountLinkedElsewhereError,
)
from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.sub.google.root import AuthGoogle, AuthGoogleNotFoundError
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.use_case.link_google import (
    LinkGoogleArgs,
    LinkGoogleUseCase,
)
from jupiter.core.auth.testing.builders import (
    CALLBACK_URI,
    google_user_info,
    link_google,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.errors import InputValidationError

_ARGS = LinkGoogleArgs(
    google_auth_code=GoogleAuthCode("the-code"), callback_uri=CALLBACK_URI
)


async def test_the_users_google_account_is_linked(make_world: MakeWorld) -> None:
    """With the code Google sent back, and the address it was sent to."""
    client = FakeGoogleOauthClient(google_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        await world.execute(LinkGoogleUseCase, _ARGS)

        async with world.uow() as uow:
            auth = await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)

    assert client.codes == [("the-code", CALLBACK_URI)]
    assert auth.google_subject_id == GoogleSubjectId("s-1")


async def test_an_account_of_someone_else_is_refused(make_world: MakeWorld) -> None:
    """And nothing is linked."""
    client = FakeGoogleOauthClient(google_user_info(subject="s-1"))
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await link_google(world, bob, subject="s-1")

        with pytest.raises(ProviderAccountLinkedElsewhereError):
            await world.execute(LinkGoogleUseCase, _ARGS)

        async with world.uow() as uow:
            with pytest.raises(AuthGoogleNotFoundError):
                await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """It only signs in with a password."""
    with pytest.raises(InputValidationError, match="not enabled"):
        await world.execute(LinkGoogleUseCase, _ARGS)


async def test_a_picture_that_cannot_be_used_does_not_stop_the_link(
    make_world: MakeWorld,
) -> None:
    """A picture from anywhere but Google's hosts is not downloaded."""
    client = FakeGoogleOauthClient(
        google_user_info(picture_url="http://example.com/picture.png")
    )
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        await world.execute(LinkGoogleUseCase, _ARGS)

        user = await world.user()
        async with world.uow() as uow:
            await uow.get_for(AuthGoogle).load_by_parent(world.user_ref_id)

    assert user.avatar_image_ref_id is None
