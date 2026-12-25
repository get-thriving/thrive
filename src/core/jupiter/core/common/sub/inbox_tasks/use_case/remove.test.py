"""Tests for removing an inbox task."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_chore_task,
    a_todo_task,
)
from jupiter.core.common.sub.inbox_tasks.use_case.archive import (
    InboxTaskArchiveArgs,
    InboxTaskArchiveUseCase,
)
from jupiter.core.common.sub.inbox_tasks.use_case.remove import (
    InboxTaskRemoveArgs,
    InboxTaskRemoveUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_task_is_removed_by_the_user(world: World) -> None:
    """Archived or not, it is gone for good."""
    live = await a_chore_task(world)
    archived = await a_chore_task(world)
    await world.execute(
        InboxTaskArchiveUseCase, InboxTaskArchiveArgs(ref_id=archived.ref_id)
    )

    await world.execute(InboxTaskRemoveUseCase, InboxTaskRemoveArgs(ref_id=live.ref_id))
    await world.execute(
        InboxTaskRemoveUseCase, InboxTaskRemoveArgs(ref_id=archived.ref_id)
    )

    async with world.uow() as uow:
        for task in (live, archived):
            found = await uow.get_for(InboxTask).load_optional_by_id(
                task.ref_id, allow_archived=True
            )
            assert found is None


async def test_a_todos_task_goes_only_with_the_todo(world: World) -> None:
    """It is the todo's body."""
    task = await a_todo_task(world)

    with pytest.raises(InputValidationError, match="Cannot remove a linked"):
        await world.execute(
            InboxTaskRemoveUseCase, InboxTaskRemoveArgs(ref_id=task.ref_id)
        )


async def test_another_user_cannot_remove_my_task(world: World) -> None:
    """Not without its source being shared with them."""
    task = await a_chore_task(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            InboxTaskRemoveUseCase, InboxTaskRemoveArgs(ref_id=task.ref_id), as_user=bob
        )
