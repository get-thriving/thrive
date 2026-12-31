"""Tests for creating or signing in a user Google vouched for."""

from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.application.service.google_login import GoogleLoginService
from jupiter.core.application.use_case.init_create_user_or_login_google import (
    InitCreateUserOrLoginGoogleUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.auth.service.check_email_not_taken_by_other_method import (
    AccountExistsWithOtherAuthMethodError,
)
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.user_info import GoogleUserInfo
from jupiter.core.auth.testing.builders import (
    google_refresh_token_plain,
    google_user_info,
    oauth_properties,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.backend_blend import JupiterEmailVerificationStrategy
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.testing.world import MakeWorld, World
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User, UserAlreadyExistsButIsArchivedError
from jupiter.core.users.sub.web_ui_settings.root import WebUiSettings
from jupiter.framework.errors import InputValidationError


def _bob(**overrides: Any) -> GoogleUserInfo:
    """What Google tells us about Bob."""
    fields: dict[str, Any] = {
        "subject": "bob-1",
        "email": "bob@example.com",
        "name": "Bob Google",
    }
    fields.update(overrides)
    return google_user_info(**fields)


def _service(world: World) -> GoogleLoginService:
    return GoogleLoginService(
        world.ports,
        world.global_properties,
        world.time,
        world.use_case(InitCreateUserOrLoginGoogleUseCase)._auth_token_stamper,
    )


async def _sign_in(world: World, info: GoogleUserInfo) -> User:
    context = SimpleNamespace(domain_context=world.domain_context())
    user, token = await _service(world).create_or_login(
        context,  # type: ignore[arg-type]
        info,
    )
    assert world.verify_auth_token(token).user_ref_id == user.ref_id
    return user


async def _auth_of(world: World, user: User) -> AuthGoogle:
    async with world.uow() as uow:
        return await uow.get_for(AuthGoogle).load_by_parent(user.ref_id)


async def test_a_deployment_without_google_refuses(world: World) -> None:
    """It signs in with passwords only."""
    with pytest.raises(InputValidationError, match="not enabled"):
        _service(world).check_enabled()


async def test_a_deployment_without_a_client_is_misconfigured(
    make_world: MakeWorld,
) -> None:
    """Google is on, but nothing talks to it."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(RuntimeError, match="not configured"):
            _service(world).check_enabled()


async def test_someone_new_gets_an_account(make_world: MakeWorld) -> None:
    """With what every user has, and Google linked."""
    async with make_world(
        global_properties=oauth_properties(),
        google_oauth_client=FakeGoogleOauthClient(),
    ) as world:
        _service(world).check_enabled()
        bob = await _sign_in(world, _bob())

        assert bob.email_address == EmailAddress("bob@example.com")
        assert bob.name == UserName("Bob Google")
        assert bob.verified
        auth = await _auth_of(world, bob)
        assert auth.google_subject_id == GoogleSubjectId("bob-1")
        assert google_refresh_token_plain(auth.refresh_token) == "google-refresh-1"
        async with world.uow() as uow:
            for kind in (
                ScoreLog,
                AdminDomain,
                MachineAccessDomain,
                WebUiSettings,
                NotificationSettings,
            ):
                assert await uow.get_for(kind).load_by_parent(bob.ref_id) is not None


async def test_someone_new_without_a_refresh_token_is_refused(
    make_world: MakeWorld,
) -> None:
    """There would be no way to sync them later."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(InputValidationError, match="refresh token"):
            await _sign_in(world, _bob(refresh_token=None))


async def test_signing_in_again_is_the_same_user(make_world: MakeWorld) -> None:
    """With the new refresh token, or the old one when there is none."""
    async with make_world(global_properties=oauth_properties()) as world:
        bob = await _sign_in(world, _bob())

        again = await _sign_in(
            world,
            _bob(refresh_token="google-refresh-2"),  # nosec B106 - not a real secret
        )  # nosec B106 - not a real secret
        assert again.ref_id == bob.ref_id
        auth = await _auth_of(world, bob)
        assert google_refresh_token_plain(auth.refresh_token) == "google-refresh-2"

        await _sign_in(world, _bob(refresh_token=None))
        auth = await _auth_of(world, bob)
        assert google_refresh_token_plain(auth.refresh_token) == "google-refresh-2"


async def test_an_address_with_a_password_is_pointed_at_it(world: World) -> None:
    """The world's user signed up with one."""
    ada = await world.user()

    with pytest.raises(AccountExistsWithOtherAuthMethodError, match="password"):
        await _sign_in(world, google_user_info(email=str(ada.email_address)))


async def test_a_closed_account_cannot_sign_in(make_world: MakeWorld) -> None:
    """Even with Google still linked, and nothing of it changes."""
    async with make_world(global_properties=oauth_properties()) as world:
        bob = await _sign_in(world, _bob())
        async with world.uow() as uow:
            await uow.get_for(User).save(
                bob.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
            )

        with pytest.raises(UserAlreadyExistsButIsArchivedError):
            await _sign_in(
                world,
                _bob(
                    refresh_token="google-refresh-2"
                ),  # nosec B106 - not a real secret
            )  # nosec B106 - not a real secret

        # What the account holds stays as it was closed.
        auth = await _auth_of(world, bob)
        assert google_refresh_token_plain(auth.refresh_token) == "google-refresh-1"


async def test_an_unverified_address_is_sent_a_code(make_world: MakeWorld) -> None:
    """Where the deployment verifies addresses."""
    async with make_world(
        global_properties=oauth_properties(JupiterEmailVerificationStrategy.VERIFY)
    ) as world:
        sent_before = len(world.email_sender.verification_emails)
        bob = await _sign_in(world, _bob(verified=False))
        trusted = await _sign_in(
            world,
            google_user_info(subject="carol-1", email="carol@example.com"),
        )

        assert not bob.verified
        assert trusted.verified
        sent = world.email_sender.verification_emails[sent_before:]
        assert [s.email_address for s in sent] == [EmailAddress("bob@example.com")]
