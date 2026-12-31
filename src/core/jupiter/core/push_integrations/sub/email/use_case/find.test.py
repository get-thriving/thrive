"""Tests for finding the email tasks of a workspace."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.use_case.archive import (
    EmailTaskArchiveArgs,
    EmailTaskArchiveUseCase,
)
from jupiter.core.push_integrations.sub.email.use_case.find import (
    EmailTaskFindArgs,
    EmailTaskFindResult,
    EmailTaskFindUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    an_email_task,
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


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    with_inbox_tasks: bool | None = None,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> EmailTaskFindResult:
    return await world.execute(
        EmailTaskFindUseCase,
        EmailTaskFindArgs(
            allow_archived=allow_archived,
            include_inbox_task=with_inbox_tasks,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_tasks_are_found(world: World) -> None:
    """Archived ones only when asked; only those asked for; inbox tasks when asked."""
    await with_push_integrations(world)
    first = await an_email_task(world)
    second = await an_email_task(world, "Dinner instead?")
    gone = await an_email_task(world, "Old news")
    await world.execute(
        EmailTaskArchiveUseCase, EmailTaskArchiveArgs(ref_id=gone.ref_id)
    )

    live = await _find(world)
    everything = await _find(world, allow_archived=True, with_inbox_tasks=True)
    some = await _find(world, filter_ref_ids=[second.ref_id, gone.ref_id])

    assert {e.email_task.ref_id for e in live.entries} == {first.ref_id, second.ref_id}
    assert all(e.inbox_task is None for e in live.entries)
    assert len(everything.entries) == 3
    assert all(
        e.inbox_task is not None and e.inbox_task.owner.ref_id == e.email_task.ref_id
        for e in everything.entries
    )
    assert [e.email_task.ref_id for e in some.entries] == [second.ref_id]


async def test_another_user_finds_only_their_own(world: World) -> None:
    """Even when they name the tasks of others."""
    await with_push_integrations(world)
    mine = await an_email_task(world)
    bob = await _bob(world)
    bobs = await an_email_task(world, "Dinner instead?", as_user=bob)

    result = await _find(world, as_user=bob)
    named = await _find(world, filter_ref_ids=[mine.ref_id], as_user=bob)

    assert [e.email_task.ref_id for e in result.entries] == [bobs.ref_id]
    assert named.entries == []


async def test_email_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    with pytest.raises(UnavailableForContextError):
        await _find(world)
