"""Tests for loading an inbox task."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_chore_task,
    a_todo_task,
)
from jupiter.core.common.sub.inbox_tasks.use_case.archive import (
    InboxTaskArchiveArgs,
    InboxTaskArchiveUseCase,
)
from jupiter.core.common.sub.inbox_tasks.use_case.load import (
    InboxTaskLoadArgs,
    InboxTaskLoadUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_task_is_loaded_with_its_source(world: World) -> None:
    """And the user who owns it."""
    task = await a_todo_task(world)

    result = await world.execute(
        InboxTaskLoadUseCase, InboxTaskLoadArgs(ref_id=task.ref_id, allow_archived=None)
    )

    assert result.inbox_task.ref_id == task.ref_id
    assert result.todo_task is not None
    assert result.owner.ref_id == world.user_ref_id


async def test_an_archived_task_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    task = await a_chore_task(world)
    await world.execute(
        InboxTaskArchiveUseCase, InboxTaskArchiveArgs(ref_id=task.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            InboxTaskLoadUseCase,
            InboxTaskLoadArgs(ref_id=task.ref_id, allow_archived=False),
        )
    result = await world.execute(
        InboxTaskLoadUseCase, InboxTaskLoadArgs(ref_id=task.ref_id, allow_archived=True)
    )
    assert result.inbox_task.archived


async def test_another_user_cannot_load_my_task(world: World) -> None:
    """Not without its source being shared with them."""
    task = await a_todo_task(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            InboxTaskLoadUseCase,
            InboxTaskLoadArgs(ref_id=task.ref_id, allow_archived=None),
            as_user=bob,
        )
