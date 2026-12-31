"""Tests for loading what the app needs before anything else."""

from jupiter.core.application.use_case.load_top_level_info import (
    LoadTopLevelInfoArgs,
    LoadTopLevelInfoResult,
    LoadTopLevelInfoUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.testing.builders import link_google
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.env import Env
from jupiter.core.features import UserFeature
from jupiter.core.hosting import Hosting
from jupiter.core.testing.world import AS_GUEST, AsGuest, World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World, as_user: EntityId | AsGuest | None = None
) -> LoadTopLevelInfoResult:
    return await world.execute(
        LoadTopLevelInfoUseCase, LoadTopLevelInfoArgs(), as_user=as_user
    )


async def test_a_guest_gets_the_instance_and_its_defaults(world: World) -> None:
    """And nothing about any user."""
    result = await _load(world, AS_GUEST)

    assert result.env == Env.LOCAL
    assert result.hosting == Hosting.LOCAL
    assert not result.needs_first_user
    assert result.default_workspace_name == WorkspaceName("Work")
    assert result.user is None
    assert result.workspace is None
    assert result.access is None
    assert result.user_avatar_url is None
    assert result.user_linked_auth_methods == []
    assert result.user_score_overview is None


async def test_a_user_gets_themselves_and_their_workspace(world: World) -> None:
    """With how they sign in and where they stand with their license."""
    await link_google(world)

    result = await _load(world)

    assert result.user == await world.user()
    assert result.workspace == await world.workspace()
    assert set(result.user_linked_auth_methods) == {
        UserAuthMethod.LOCAL,
        UserAuthMethod.GOOGLE,
    }
    assert result.access is not None
    assert result.user_avatar_url is not None
    assert result.user_score_overview is None
    assert result.user_streak_overview is None


async def test_the_scores_come_with_gamification_on(world: World) -> None:
    """At nothing for a new user."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    result = await _load(world)

    assert result.user_score_overview is not None
    assert result.user_score_overview.lifetime_score.total_score == 0
    assert result.user_streak_overview is not None
    assert result.user_streak_overview.any_task.current_run is None


async def test_a_user_without_a_workspace_yet_gets_none(world: World) -> None:
    """They make one next."""
    bob = await world.sign_up_without_a_workspace(EmailAddress("bob@example.com"))

    result = await _load(world, bob)

    assert result.user is not None
    assert result.user.ref_id == bob
    assert result.workspace is None
    assert result.user_score_overview is None


async def test_a_token_for_a_user_who_is_gone_is_a_guest(world: World) -> None:
    """Their account was removed since."""
    result = await _load(world, EntityId("999"))

    assert result.user is None
    assert result.workspace is None
    assert result.user_linked_auth_methods == []


async def test_a_user_whose_workspace_is_archived_gets_none(world: World) -> None:
    """It is not meant to happen, but it must not break every page."""
    async with world.uow() as uow:
        workspace = await uow.get_for(Workspace).load_by_id(world.workspace_ref_id)
        await uow.get_for(Workspace).save(
            workspace.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    result = await _load(world, world.user_ref_id)

    assert result.user is not None
    assert result.workspace is None
