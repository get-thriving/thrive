"""Builders for the ways users sign in, on a `World`. See ADR 0027."""

import dataclasses

from jupiter.core.application.use_case.init_create_user_or_login_google import (
    InitCreateUserOrLoginGoogleArgs,
    InitCreateUserOrLoginGoogleUseCase,
)
from jupiter.core.auth.sub.apple.refresh_token_encrypted import (
    AppleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.sub.apple.user_info import AppleUserInfo
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.sub.google.refresh_token_encrypted import (
    GoogleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.google.refresh_token_plain import GoogleRefreshTokenPlain
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.user_info import GoogleUserInfo
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.auth.testing.oauth_keys import REFRESH_TOKEN_KEY
from jupiter.core.backend_blend import (
    JupiterAuthProvider,
    JupiterEmailVerificationStrategy,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.config import JupiterGlobalProperties
from jupiter.core.env import Env
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId


async def new_recovery_token(
    world: World, user_ref_id: EntityId | None = None
) -> RecoveryTokenPlain:
    """A recovery token the user holds, as if they had just been shown it.

    Signing up shows the user their token once, and keeps only its hash, so a
    test rotates it to have one in hand.
    """
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(
            user_ref_id or world.user_ref_id
        )
        stored = await uow.get_for(RecoveryToken).load_by_parent(auth.ref_id)
        rotated, plain = stored.rotate(world.domain_context())
        await uow.get_for(RecoveryToken).save(rotated)
    return plain


async def mark_verified(world: World, user_ref_id: EntityId | None = None) -> None:
    """The user proved they own their email address."""
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id or world.user_ref_id)
        await uow.get_for(User).save(user.mark_verified(world.domain_context()))


async def stored_as_unverified(world: World, user_ref_id: EntityId) -> None:
    """The user is stored as not verified, though they have a workspace.

    Signing up no longer leads there, as a workspace needs a verified email
    address, but users from before that rule can be so.
    """
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id)
        await uow.get_for(User).save(dataclasses.replace(user, verified=False))


async def without_a_password(
    world: World, user_ref_id: EntityId | None = None, *, verified: bool = True
) -> None:
    """The user signs in some other way: they have no password.

    As a user who signed up with Google or Apple, who is verified unless told
    otherwise.
    """
    user_ref_id = user_ref_id or world.user_ref_id
    ctx = world.domain_context()
    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(user_ref_id)
        await uow.get_for(RecoveryToken).remove_by_parent(ctx, auth.ref_id)
        await uow.get_for(AuthLocal).remove_by_parent(ctx, user_ref_id)
    if verified:
        await mark_verified(world, user_ref_id)


def verifying_properties() -> JupiterGlobalProperties:
    """A deployment where new users verify their email, with real random codes.

    A local deployment always sends the same code, so this one is on staging.
    """
    return make_global_properties(
        email_verification_strategy=JupiterEmailVerificationStrategy.VERIFY,
        env=Env.STAGING,
    )


async def unverified_user(world: World, email: str = "bob@example.com") -> EntityId:
    """A user who signed up and has not verified their email yet.

    The world must verify emails, as with `verifying_properties`. They have no
    workspace: they can't make one before they verify.
    """
    return await world.sign_up_without_a_workspace(EmailAddress(email), name="Bob")


def last_code_sent(
    world: World, email: str = "bob@example.com"
) -> VerificationCodePlain:
    """The verification code last emailed to an address."""
    codes = [
        sent.verification_code
        for sent in world.email_sender.verification_emails
        if sent.email_address == EmailAddress(email)
    ]
    return codes[-1]


CALLBACK_URI = SystemUrl("https://app.example.com/app/lifecycle/init/google/ready")


def oauth_properties(
    email_verification_strategy: JupiterEmailVerificationStrategy = (
        JupiterEmailVerificationStrategy.NONE
    ),
) -> JupiterGlobalProperties:
    """A deployment where users also sign in with Google and Apple."""
    return make_global_properties(
        auth_provider=JupiterAuthProvider.LOCAL_GOOGLE_APPLE,
        email_verification_strategy=email_verification_strategy,
    )


def google_refresh_token(plain: str) -> GoogleRefreshTokenEncrypted:
    """A Google refresh token, encrypted as the fakes expect."""
    return GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain(plain), REFRESH_TOKEN_KEY
    )


def google_refresh_token_plain(token: GoogleRefreshTokenEncrypted) -> str:
    """What a Google refresh token is, decrypted."""
    return token.to_plain(REFRESH_TOKEN_KEY).token_raw


def apple_refresh_token(plain: str) -> AppleRefreshTokenEncrypted:
    """An Apple refresh token, encrypted as the fakes expect."""
    return AppleRefreshTokenEncrypted.from_plain(
        AppleRefreshTokenPlain(plain), REFRESH_TOKEN_KEY
    )


def apple_refresh_token_plain(token: AppleRefreshTokenEncrypted) -> str:
    """What an Apple refresh token is, decrypted."""
    return token.to_plain(REFRESH_TOKEN_KEY).token_raw


def google_user_info(
    *,
    subject: str = "google-subject-1",
    email: str = "ada@example.com",
    name: str = "Ada Google",
    verified: bool = True,
    picture_url: str | None = None,
    refresh_token: str | None = "google-refresh-1",
) -> GoogleUserInfo:
    """What Google tells us about someone who signed in."""
    return GoogleUserInfo(
        google_subject_id=GoogleSubjectId(subject),
        email_address=EmailAddress(email),
        user_name=UserName(name),
        verified=verified,
        picture_url=picture_url,
        encrypted_refresh_token=(
            google_refresh_token(refresh_token) if refresh_token is not None else None
        ),
    )


def apple_user_info(
    *,
    subject: str = "apple-subject-1",
    email: str = "ada@example.com",
    name: str = "Ada Apple",
    verified: bool = True,
    refresh_token: str | None = "apple-refresh-1",
) -> AppleUserInfo:
    """What Apple tells us about someone who signed in."""
    return AppleUserInfo(
        apple_subject_id=AppleSubjectId(subject),
        email_address=EmailAddress(email),
        user_name=UserName(name),
        verified=verified,
        encrypted_refresh_token=(
            apple_refresh_token(refresh_token) if refresh_token is not None else None
        ),
    )


async def link_google(
    world: World,
    user_ref_id: EntityId | None = None,
    *,
    subject: str = "google-subject-1",
    refresh_token: str = "google-refresh-1",
) -> AuthGoogle:
    """The user has a Google account linked."""
    async with world.uow() as uow:
        return await uow.get_for(AuthGoogle).create(
            AuthGoogle.new_auth_google(
                world.domain_context(),
                user_ref_id=user_ref_id or world.user_ref_id,
                google_subject_id=GoogleSubjectId(subject),
                refresh_token=google_refresh_token(refresh_token),
            )
        )


async def link_apple(
    world: World,
    user_ref_id: EntityId | None = None,
    *,
    subject: str = "apple-subject-1",
    refresh_token: str = "apple-refresh-1",
) -> AuthApple:
    """The user has an Apple account linked."""
    async with world.uow() as uow:
        return await uow.get_for(AuthApple).create(
            AuthApple.new_auth_apple(
                world.domain_context(),
                user_ref_id=user_ref_id or world.user_ref_id,
                apple_subject_id=AppleSubjectId(subject),
                refresh_token=apple_refresh_token(refresh_token),
            )
        )


async def signed_up_with_google(
    world: World, client: FakeGoogleOauthClient, user_info: GoogleUserInfo
) -> EntityId:
    """Someone signed up with their Google account.

    The world must sign in with Google, with `client` as its Google client.
    """
    client.user_info = user_info
    result = await world.execute(
        InitCreateUserOrLoginGoogleUseCase,
        InitCreateUserOrLoginGoogleArgs(
            google_auth_code=GoogleAuthCode("a-code"),
            callback_uri=CALLBACK_URI,
        ),
        as_user=AS_GUEST,
    )
    return result.new_user.ref_id
