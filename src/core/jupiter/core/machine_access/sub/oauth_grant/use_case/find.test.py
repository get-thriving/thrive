"""Tests for finding the OAuth grants of a user."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.archive import (
    OAuthGrantArchiveArgs,
    OAuthGrantArchiveUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.find import (
    OAuthGrantFindArgs,
    OAuthGrantFindUseCase,
)
from jupiter.core.machine_access.testing.builders import connected_grant, start_grant
from jupiter.core.testing.world import World


async def test_finds_only_the_connected_apps_of_the_user(world: World) -> None:
    """A consent that was never followed through is not a connection."""
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    connected = await connected_grant(world)
    await start_grant(world)
    await connected_grant(world, as_user=other_user)

    result = await world.execute(
        OAuthGrantFindUseCase, OAuthGrantFindArgs(allow_archived=None)
    )

    assert [grant.ref_id for grant in result.oauth_grants] == [connected.grant_ref_id]
    assert result.oauth_grants[0].status == OAuthGrantStatus.ACTIVE


async def test_revoked_grants_only_when_asked(world: World) -> None:
    """They are left out otherwise."""
    kept = await connected_grant(world)
    revoked = await connected_grant(world)
    await world.execute(
        OAuthGrantArchiveUseCase, OAuthGrantArchiveArgs(ref_id=revoked.grant_ref_id)
    )

    live = await world.execute(
        OAuthGrantFindUseCase, OAuthGrantFindArgs(allow_archived=False)
    )
    every = await world.execute(
        OAuthGrantFindUseCase, OAuthGrantFindArgs(allow_archived=True)
    )

    assert [grant.ref_id for grant in live.oauth_grants] == [kept.grant_ref_id]
    assert {grant.ref_id: grant.status for grant in every.oauth_grants} == {
        kept.grant_ref_id: OAuthGrantStatus.ACTIVE,
        revoked.grant_ref_id: OAuthGrantStatus.REVOKED,
    }
