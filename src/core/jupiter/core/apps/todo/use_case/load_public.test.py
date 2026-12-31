"""Tests for loading a published todo task, as anyone."""

import pytest
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.apps.todo.use_case.archive import (
    TodoTaskArchiveArgs,
    TodoTaskArchiveUseCase,
)
from jupiter.core.apps.todo.use_case.load_public import (
    TodoTaskLoadPublicArgs,
    TodoTaskLoadPublicUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_todo_task_is_loaded_by_anyone(world: World) -> None:
    """With what hangs off it, but no access status, as no one is asking."""
    created = await a_todo(world)
    await dress_up(world, todo_link(created.new_todo_task))
    published = await publish_entity(
        world, todo_link(created.new_todo_task), activate=True
    )

    result = await world.execute(
        TodoTaskLoadPublicUseCase,
        TodoTaskLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.todo_task.ref_id == created.new_todo_task.ref_id
    assert result.inbox_task.ref_id == created.new_inbox_task.ref_id
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    created = await a_todo(world)
    draft = await publish_entity(world, todo_link(created.new_todo_task))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            TodoTaskLoadPublicUseCase,
            TodoTaskLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a todo task."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a todo task"):
        await world.execute(
            TodoTaskLoadPublicUseCase,
            TodoTaskLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_an_archived_todo_task_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    created = await a_todo(world)
    published = await publish_entity(
        world, todo_link(created.new_todo_task), activate=True
    )
    await world.execute(
        TodoTaskArchiveUseCase,
        TodoTaskArchiveArgs(ref_id=created.new_todo_task.ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TodoTaskLoadPublicUseCase,
            TodoTaskLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
