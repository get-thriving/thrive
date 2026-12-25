"""Tests for loading a published habit stack, as anyone."""

import pytest
from jupiter.core.apps.habits.sub.stack.use_case.archive import (
    HabitStackArchiveArgs,
    HabitStackArchiveUseCase,
)
from jupiter.core.apps.habits.sub.stack.use_case.load_public import (
    HabitStackLoadPublicArgs,
    HabitStackLoadPublicUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(world: World, external_id: PublishExternalId) -> object:
    return await world.execute(
        HabitStackLoadPublicUseCase,
        HabitStackLoadPublicArgs(external_id=external_id),
        as_user=AS_GUEST,
    )


async def test_a_published_stack_is_loaded_by_anyone(world: World) -> None:
    """With its habits, but not its publishing or anyone's access."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    published = await publish_entity(world, habit_stack_link(stack), activate=True)

    result = await world.execute(
        HabitStackLoadPublicUseCase,
        HabitStackLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.habit_stack.ref_id == stack.ref_id
    assert [it.ref_id for it in result.habits] == [habit.ref_id]
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    stack = await a_habit_stack(world)
    draft = await publish_entity(world, habit_stack_link(stack))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published habit is not a habit stack."""
    habit = await a_habit(world)
    published = await publish_entity(world, habit_link(habit), activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a habit stack"):
        await _load(world, published.external_id)


async def test_an_archived_stack_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    stack = await a_habit_stack(world)
    published = await publish_entity(world, habit_stack_link(stack), activate=True)
    await world.execute(
        HabitStackArchiveUseCase, HabitStackArchiveArgs(ref_id=stack.ref_id)
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_only_the_owner_publishes_a_stack(world: World) -> None:
    """A writer cannot put it before the public."""
    bob = await another_user(world)
    stack = await a_habit_stack(world)
    await invite(world, habit_stack_link(stack), bob, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await publish_entity(world, habit_stack_link(stack), activate=True, as_user=bob)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return habit_stack_link(await a_habit_stack(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
