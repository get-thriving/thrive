"""Tests for updating an email task."""

import pytest
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.common.sub.inbox_tasks.use_case.archive import (
    InboxTaskArchiveArgs,
    InboxTaskArchiveUseCase,
)
from jupiter.core.push_integrations.sub.email.use_case.update import (
    EmailTaskUpdateArgs,
    EmailTaskUpdateResult,
    EmailTaskUpdateUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    an_email_task,
    email_task_update_args,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World, args: EmailTaskUpdateArgs, *, as_user: EntityId | None = None
) -> EmailTaskUpdateResult:
    return await world.execute(EmailTaskUpdateUseCase, args, as_user=as_user)


async def test_the_inbox_task_follows_the_task(world: World) -> None:
    """At once, from the new values."""
    await with_push_integrations(world)
    task = await an_email_task(world)

    result = await _update(
        world,
        email_task_update_args(
            task, subject="Dinner instead?", generation_eisen=Eisen.IMPORTANT
        ),
    )

    assert result.updated_email_task.subject == "Dinner instead?"
    assert result.updated_email_task.generation_extra_info.eisen == Eisen.IMPORTANT
    assert result.updated_inbox_task is not None
    assert result.updated_inbox_task.eisen == Eisen.IMPORTANT
    [stored] = await inbox_tasks_of(world, task)
    assert stored.eisen == Eisen.IMPORTANT
    assert "Dinner instead?" in (stored.notes or "")


async def test_a_task_without_a_live_inbox_task_updates(world: World) -> None:
    """There is no inbox task to update in the same step."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    [inbox_task] = await inbox_tasks_of(world, task)
    await world.execute(
        InboxTaskArchiveUseCase, InboxTaskArchiveArgs(ref_id=inbox_task.ref_id)
    )

    result = await _update(
        world, email_task_update_args(task, subject="Dinner instead?")
    )

    assert result.updated_email_task.subject == "Dinner instead?"
    assert result.updated_inbox_task is None


async def test_only_the_owner_updates_it(world: World) -> None:
    """Another user is refused."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    bob = await another_user(world, "Bob")
    await with_push_integrations(world, await workspace_of(world, bob))

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world, email_task_update_args(task, subject="Dinner instead?"), as_user=bob
        )


async def test_email_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    await with_push_integrations(world, on=False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, email_task_update_args(task, subject="Dinner instead?"))
