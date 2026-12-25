"""Tests for archiving an email task."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.use_case.archive import (
    EmailTaskArchiveArgs,
    EmailTaskArchiveUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _stored(world: World, task: EmailTask) -> EmailTask | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(EmailTask).load_by_id(
                task.ref_id, allow_archived=True
            )
        except EntityNotFoundError:
            return None


async def _bob(world: World) -> EntityId:
    bob = await another_user(world, "Bob")
    await with_push_integrations(world, await workspace_of(world, bob))
    return bob


async def _archive(
    world: World, task: EmailTask, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        EmailTaskArchiveUseCase,
        EmailTaskArchiveArgs(ref_id=task.ref_id),
        as_user=as_user,
    )


async def test_the_task_and_its_inbox_task_are_archived(world: World) -> None:
    """Both stay, archived."""
    await with_push_integrations(world)
    task = await an_email_task(world)

    await _archive(world, task)

    stored = await _stored(world, task)
    assert stored is not None
    assert stored.archived
    assert [t.archived for t in await inbox_tasks_of(world, task)] == [True]


async def test_only_the_owner_archives_it(world: World) -> None:
    """Another user is refused."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    bob = await _bob(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, task, as_user=bob)

    stored = await _stored(world, task)
    assert stored is not None
    assert not stored.archived


async def test_email_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    await with_push_integrations(world, on=False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, task)
