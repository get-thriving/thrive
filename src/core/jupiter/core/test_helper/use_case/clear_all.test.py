"""Tests for a test clearing a user and their workspace back to fresh."""

import pytest
from jupiter.core.application.use_case.login_local import (
    LoginLocalArgs,
    LoginLocalUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.testing.builders import an_aspect, the_root_aspect
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.sub.local.root import IncorrectPasswordError
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.common.timezone import Timezone
from jupiter.core.env import Env
from jupiter.core.features import WorkspaceFeature
from jupiter.core.test_helper.use_case.clear_all import (
    ClearAllArgs,
    ClearAllUseCase,
)
from jupiter.core.testing.world import AS_GUEST, DEFAULT_PASSWORD, World
from jupiter.core.users.name import UserName
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.framework.base.entity_id import EntityId


def _args(
    current_password: str = DEFAULT_PASSWORD,
    workspace_feature_flags: set[WorkspaceFeature] | None = None,
) -> ClearAllArgs:
    return ClearAllArgs(
        user_name=UserName("Ada Again"),
        user_timezone=Timezone("Asia/Tokyo"),
        user_feature_flags=None,
        auth_current_password=PasswordPlain(current_password),
        auth_new_password=PasswordNewPlain.from_raw("Fresh-Passw0rd!"),
        auth_new_password_repeat=PasswordNewPlain.from_raw("Fresh-Passw0rd!"),
        workspace_name=WorkspaceName("Fresh"),
        workspace_root_aspect_name=AspectName("Everything"),
        workspace_feature_flags=workspace_feature_flags,
    )


async def _todos_of(world: World, workspace_ref_id: EntityId) -> list[TodoTask]:
    async with world.uow() as uow:
        domain = await uow.get_for(TodoDomain).load_by_parent(workspace_ref_id)
        return await uow.get_for(TodoTask).find_all(domain.ref_id)


async def test_what_was_made_is_gone_and_settings_are_back(world: World) -> None:
    """With the names and password the test asks for."""
    await a_todo(world)
    await an_aspect(world, "Health")

    await world.execute(ClearAllUseCase, _args())

    assert await _todos_of(world, world.workspace_ref_id) == []
    user = await world.user()
    assert user.name == UserName("Ada Again")
    assert user.timezone == Timezone("Asia/Tokyo")
    assert (await world.workspace()).name == WorkspaceName("Fresh")
    root = await the_root_aspect(world)
    assert root.name == AspectName("Everything")
    assert root.order_of_child_aspects == []
    await world.execute(
        LoginLocalUseCase,
        LoginLocalArgs(
            email_address=EmailAddress("ada@example.com"),
            password=PasswordPlain("Fresh-Passw0rd!"),
        ),
        as_user=AS_GUEST,
    )


async def test_the_workspace_works_as_new_afterwards(world: World) -> None:
    """Its roots are the user's again, and its licenses back as a new one's."""
    await a_todo(world)
    await world.execute(ClearAllUseCase, _args())

    await a_todo(world, "After")
    await an_aspect(world, "Health")

    assert [str(t.name) for t in await _todos_of(world, world.workspace_ref_id)] == [
        "After"
    ]


async def test_the_features_asked_for_are_the_ones_on(world: World) -> None:
    """And the rest are off."""
    await world.execute(
        ClearAllUseCase, _args(workspace_feature_flags={WorkspaceFeature.HABITS})
    )

    flags = (await world.workspace()).feature_flags
    assert flags[WorkspaceFeature.HABITS]
    assert not flags[WorkspaceFeature.CHORES]


async def test_another_users_things_stay(world: World) -> None:
    """Only the user's own are cleared."""
    bob = await another_user(world, "Bob")
    await a_todo(world, "Bob's", as_user=bob)

    await world.execute(ClearAllUseCase, _args())

    todos = await _todos_of(world, await workspace_of(world, bob))
    assert [str(t.name) for t in todos] == ["Bob's"]


async def test_a_wrong_current_password_is_refused(world: World) -> None:
    """It is checked as a change of password is."""
    with pytest.raises(IncorrectPasswordError):
        await world.execute(ClearAllUseCase, _args(current_password="Wrong-1!"))


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert ClearAllUseCase.get_excluded_globally() == [Env.PRODUCTION]
