"""Tests for the daily sync of the users who sign in with Google."""

import pytest
from jupiter.core.application.use_case.close_account import (
    CloseAccountArgs,
    CloseAccountUseCase,
)
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.google.use_case.sync_google_user_data_do_all import (
    SyncGoogleUserDataDoAllArgs,
    SyncGoogleUserDataDoAllUseCase,
)
from jupiter.core.auth.testing.builders import (
    google_refresh_token_plain,
    google_user_info,
    link_google,
    oauth_properties,
    signed_up_with_google,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId

_T_1 = "t-1"
_T_2 = "t-2"
_T_REVOKED = "t-revoked"
_T_LINUS = "t-linus"


_GRACE = google_user_info(
    subject="s-grace", email="grace@example.com", name="Grace", refresh_token=_T_1
)


async def _sync(world: World) -> None:
    await world.execute(SyncGoogleUserDataDoAllUseCase, SyncGoogleUserDataDoAllArgs())


async def _auth(world: World, user_ref_id: EntityId) -> AuthGoogle:
    async with world.uow() as uow:
        return await uow.get_for(AuthGoogle).load_by_parent(user_ref_id)


async def _user(world: World, user_ref_id: EntityId) -> User:
    async with world.uow() as uow:
        return await uow.get_for(User).load_by_id(user_ref_id)


async def test_the_profile_of_a_google_user_follows_google(
    make_world: MakeWorld,
) -> None:
    """Their name and email address are Google's, and so is the new token."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        grace = await signed_up_with_google(world, client, _GRACE)
        client.profiles[_T_1] = google_user_info(
            subject="s-grace",
            email="grace.hopper@example.com",
            name="Grace Hopper",
            refresh_token=_T_2,
        )

        await _sync(world)

        user = await _user(world, grace)
        auth = await _auth(world, grace)

    assert user.name == UserName("Grace Hopper")
    assert user.email_address == EmailAddress("grace.hopper@example.com")
    assert google_refresh_token_plain(auth.refresh_token) == _T_2


async def test_a_linked_account_does_not_change_the_profile(
    make_world: MakeWorld,
) -> None:
    """The email address is how they sign in with a password: it stays theirs."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        before = await world.user()
        await link_google(world, refresh_token=_T_1)
        client.profiles[_T_1] = google_user_info(
            email="someone.else@example.com", name="Someone Else", refresh_token=_T_2
        )

        await _sync(world)

        user = await world.user()
        auth = await _auth(world, world.user_ref_id)

    assert user.name == before.name
    assert user.email_address == before.email_address
    assert google_refresh_token_plain(auth.refresh_token) == _T_2


async def test_a_token_google_did_not_rotate_is_kept(make_world: MakeWorld) -> None:
    """Google hands out a new one only now and then."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        linked = await link_google(world, refresh_token=_T_1)
        client.profiles[_T_1] = google_user_info(refresh_token=None)

        await _sync(world)

        auth = await _auth(world, world.user_ref_id)

    assert auth == linked


async def test_an_expired_token_is_not_used(make_world: MakeWorld) -> None:
    """The user has to sign in again first."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        linked = await link_google(world, refresh_token=_T_1)
        async with world.uow() as uow:
            await uow.get_for(AuthGoogle).save(
                linked.expire_refresh_token(world.domain_context())
            )

        await _sync(world)

    assert client.synced == []


async def test_a_revoked_token_is_cleared_and_the_others_go_on(
    make_world: MakeWorld,
) -> None:
    """The user took Thrive's access back, which says nothing of anyone else."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        await link_google(world, refresh_token=_T_REVOKED)
        grace = await signed_up_with_google(world, client, _GRACE)
        client.revoked.add(_T_REVOKED)
        client.profiles[_T_1] = google_user_info(
            subject="s-grace",
            email="grace@example.com",
            name="Grace R.",
            refresh_token=None,
        )

        await _sync(world)

        revoked = await _auth(world, world.user_ref_id)
        user = await _user(world, grace)

    assert revoked.refresh_token_expired
    assert google_refresh_token_plain(revoked.refresh_token) == ""
    assert user.name == UserName("Grace R.")


async def test_a_user_who_fails_is_rolled_back_and_the_others_go_on(
    make_world: MakeWorld,
) -> None:
    """Google moved Grace to an address another user has, which can't be saved."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        ada = await world.user()
        grace = await signed_up_with_google(world, client, _GRACE)
        linus = await signed_up_with_google(
            world,
            client,
            google_user_info(
                subject="s-linus",
                email="linus@example.com",
                name="Linus",
                refresh_token=_T_LINUS,
            ),
        )
        client.profiles[_T_1] = google_user_info(
            subject="s-grace",
            email=ada.email_address.the_address,
            name="Grace",
            refresh_token=_T_2,
        )
        client.profiles[_T_LINUS] = google_user_info(
            subject="s-linus",
            email="linus@example.com",
            name="Linus T.",
            refresh_token=None,
        )

        await _sync(world)

        graces_auth = await _auth(world, grace)
        graces = await _user(world, grace)
        linuses = await _user(world, linus)

    assert google_refresh_token_plain(graces_auth.refresh_token) == _T_1
    assert graces.email_address == EmailAddress("grace@example.com")
    assert linuses.name == UserName("Linus T.")


async def test_a_deployment_without_google_skips_it(make_world: MakeWorld) -> None:
    """It only signs in with a password, whatever records are left."""
    client = FakeGoogleOauthClient()
    async with make_world(google_oauth_client=client) as world:
        await link_google(world, refresh_token=_T_1)

        await _sync(world)

    assert client.synced == []


async def test_a_deployment_without_a_client_is_misconfigured(
    make_world: MakeWorld,
) -> None:
    """Google is on, but nothing was set up to talk to it."""
    async with make_world(global_properties=oauth_properties()) as world:
        with pytest.raises(RuntimeError, match="not configured"):
            await _sync(world)


async def test_a_closed_account_is_left_alone(make_world: MakeWorld) -> None:
    """Its Google link outlives it, but there is no one to sync."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
        await link_google(
            world, bob, subject="s-bob", refresh_token="t-closed"
        )  # nosec B106 - not a real secret
        await world.execute(CloseAccountUseCase, CloseAccountArgs(), as_user=bob)

        await _sync(world)

    assert client.synced == []


async def test_a_profile_google_did_not_change_is_left_as_it_is(
    make_world: MakeWorld,
) -> None:
    """Nothing about the user is saved."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        grace = await signed_up_with_google(world, client, _GRACE)
        before = await _user(world, grace)
        client.profiles[_T_1] = google_user_info(
            subject="s-grace",
            email="grace@example.com",
            name="Grace",
            refresh_token=None,
        )

        await _sync(world)

        after = await _user(world, grace)

    assert after == before
