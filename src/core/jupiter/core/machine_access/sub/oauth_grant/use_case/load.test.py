"""Tests for loading an OAuth grant."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.archive import (
    OAuthGrantArchiveArgs,
    OAuthGrantArchiveUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.load import (
    OAuthGrantLoadArgs,
    OAuthGrantLoadUseCase,
)
from jupiter.core.machine_access.testing.builders import (
    CLIENT,
    REDIRECT,
    connected_grant,
)
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_grant_of_the_user(world: World) -> None:
    """What the page shows of it."""
    refresh = await connected_grant(world)

    result = await world.execute(
        OAuthGrantLoadUseCase,
        OAuthGrantLoadArgs(ref_id=refresh.grant_ref_id, allow_archived=None),
    )

    assert result.oauth_grant.ref_id == refresh.grant_ref_id
    assert result.oauth_grant.client_id == CLIENT
    assert result.oauth_grant.redirect_uri == REDIRECT
    assert result.oauth_grant.status == OAuthGrantStatus.ACTIVE


async def test_a_revoked_grant_only_when_asked(world: World) -> None:
    """It is not found otherwise."""
    refresh = await connected_grant(world)
    await world.execute(
        OAuthGrantArchiveUseCase, OAuthGrantArchiveArgs(ref_id=refresh.grant_ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            OAuthGrantLoadUseCase,
            OAuthGrantLoadArgs(ref_id=refresh.grant_ref_id, allow_archived=False),
        )
    result = await world.execute(
        OAuthGrantLoadUseCase,
        OAuthGrantLoadArgs(ref_id=refresh.grant_ref_id, allow_archived=True),
    )
    assert result.oauth_grant.status == OAuthGrantStatus.REVOKED


async def test_the_grant_of_another_user_does_not_exist_for_them(world: World) -> None:
    """Whether it exists is not given away."""
    refresh = await connected_grant(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            OAuthGrantLoadUseCase,
            OAuthGrantLoadArgs(ref_id=refresh.grant_ref_id, allow_archived=None),
            as_user=other_user,
        )
