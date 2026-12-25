"""Tests for revoking an OAuth grant."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.machine_access.sub.oauth_grant.root import OAuthGrant
from jupiter.core.machine_access.sub.oauth_grant.use_case.archive import (
    OAuthGrantArchiveArgs,
    OAuthGrantArchiveUseCase,
)
from jupiter.core.machine_access.testing.builders import connected_grant
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_revokes_the_grant(world: World) -> None:
    """It stays, revoked, so the user sees the app they disconnected."""
    refresh = await connected_grant(world)

    await world.execute(
        OAuthGrantArchiveUseCase, OAuthGrantArchiveArgs(ref_id=refresh.grant_ref_id)
    )

    async with world.uow() as uow:
        grant = await uow.get_for(OAuthGrant).load_by_id(
            refresh.grant_ref_id, allow_archived=True
        )
    assert grant.status_at(world.time.get_current_time()) == OAuthGrantStatus.REVOKED


async def test_the_grant_of_another_user_does_not_exist_for_them(world: World) -> None:
    """Whether it exists is not given away, and it is left alone."""
    refresh = await connected_grant(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            OAuthGrantArchiveUseCase,
            OAuthGrantArchiveArgs(ref_id=refresh.grant_ref_id),
            as_user=other_user,
        )

    async with world.uow() as uow:
        grant = await uow.get_for(OAuthGrant).load_by_id(refresh.grant_ref_id)
    assert not grant.archived
