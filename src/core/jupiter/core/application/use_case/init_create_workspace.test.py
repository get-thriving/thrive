"""Tests for creating the workspace of a user who has just signed up."""

import pytest
from jupiter.core.application.use_case.init_create_workspace import (
    InitCreateWorkspaceArgs,
    InitCreateWorkspaceUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.auth.sub.email_verification.use_case.verify import (
    VerifyEmailVerificationAttemptArgs,
    VerifyEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.auth.testing.builders import (
    google_user_info,
    last_code_sent,
    oauth_properties,
    signed_up_with_google,
    unverified_user,
    verifying_properties,
)
from jupiter.core.auth.testing.fake_google_oauth_client import FakeGoogleOauthClient
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.timezone import Timezone
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkNotFoundError,
    UserWorkspaceLinkRepository,
)
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import WorkspaceAlreadyExistsError
from jupiter.framework.auth.auth_token import InvalidAuthTokenError
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_ARGS = InitCreateWorkspaceArgs(
    timezone=Timezone("Europe/Paris"),
    birthday=Birthday(day=10, month=12),
    birth_year=BirthYear(1985),
    name=WorkspaceName("Home"),
    first_schedule_stream_name=ScheduleStreamName("Home"),
    root_aspect_name=AspectName("Life"),
    feature_flags=set(),
)


async def _has_a_workspace(world: World, user_ref_id: EntityId) -> bool:
    async with world.uow() as uow:
        try:
            await uow.get(UserWorkspaceLinkRepository).load_by_user(user_ref_id)
        except UserWorkspaceLinkNotFoundError:
            return False
    return True


async def test_the_workspace_is_for_the_user_signed_in(world: World) -> None:
    """With the recovery token of their password, shown to them once."""
    bob = await world.sign_up_without_a_workspace(EmailAddress("bob@example.com"))

    result = await world.execute(InitCreateWorkspaceUseCase, _ARGS, as_user=bob)

    async with world.uow() as uow:
        auth = await uow.get_for(AuthLocal).load_by_parent(bob)
        token = await uow.get_for(RecoveryToken).load_by_parent(auth.ref_id)
    assert result.new_workspace.name == WorkspaceName("Home")
    assert result.recovery_token is not None
    assert token.check_recovery_token(result.recovery_token)
    assert await _has_a_workspace(world, bob)


async def test_without_a_session_there_is_no_one_to_make_it_for(
    world: World,
) -> None:
    """Nobody can make the workspace, and so the recovery token, of whoever."""
    bob = await world.sign_up_without_a_workspace(EmailAddress("bob@example.com"))

    with pytest.raises(InvalidAuthTokenError):
        await world.execute(InitCreateWorkspaceUseCase, _ARGS, as_user=AS_GUEST)

    assert not await _has_a_workspace(world, bob)


async def test_the_email_address_must_be_verified_first(
    make_world: MakeWorld,
) -> None:
    """Where the instance verifies emails, it can't be skipped."""
    async with make_world(global_properties=verifying_properties()) as world:
        bob = await unverified_user(world)

        with pytest.raises(InputValidationError, match="Verify your email"):
            await world.execute(InitCreateWorkspaceUseCase, _ARGS, as_user=bob)
        assert not await _has_a_workspace(world, bob)

        await world.execute(
            VerifyEmailVerificationAttemptUseCase,
            VerifyEmailVerificationAttemptArgs(code=last_code_sent(world)),
            as_user=bob,
        )
        await world.execute(InitCreateWorkspaceUseCase, _ARGS, as_user=bob)
        assert await _has_a_workspace(world, bob)


async def test_a_user_gets_one_workspace(world: World) -> None:
    """The world's user already has theirs."""
    with pytest.raises(WorkspaceAlreadyExistsError):
        await world.execute(InitCreateWorkspaceUseCase, _ARGS)


async def test_a_user_from_google_has_no_recovery_token(make_world: MakeWorld) -> None:
    """There is no password to recover."""
    client = FakeGoogleOauthClient()
    async with make_world(
        global_properties=oauth_properties(), google_oauth_client=client
    ) as world:
        grace = await signed_up_with_google(
            world,
            client,
            google_user_info(subject="grace", email="grace@example.com", name="Grace"),
        )

        result = await world.execute(InitCreateWorkspaceUseCase, _ARGS, as_user=grace)

        assert result.recovery_token is None
        assert await _has_a_workspace(world, grace)
