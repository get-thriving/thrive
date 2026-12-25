"""Tests for the service that archives a chore."""

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.service.archive import ChoreArchiveService
from jupiter.core.apps.chores.testing.builders import (
    chore_create_args,
    chore_link,
    what_else_hangs_off,
)
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _create_chore(world: World) -> EntityId:
    result = await world.execute(ChoreCreateUseCase, chore_create_args())
    return result.new_chore.ref_id


async def _archive(world: World, chore_ref_id: EntityId) -> None:
    async with world.uow() as uow:
        chore = await uow.get_for(Chore).load_by_id(chore_ref_id, allow_archived=True)
        await ChoreArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            chore,
            JupiterArchivalReason.USER,
        )


async def test_archives_the_chore_and_its_inbox_tasks(world: World) -> None:
    """The tasks a chore generated go with it."""
    chore_ref_id = await _create_chore(world)

    await _archive(world, chore_ref_id)

    async with world.uow() as uow:
        chore = await uow.get_for(Chore).load_by_id(chore_ref_id, allow_archived=True)
        live_tasks = await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.CHORE.value, chore_ref_id),
        )
    assert chore.archived
    assert (
        chore.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
    )
    assert live_tasks == []


async def test_archiving_twice_changes_nothing(world: World) -> None:
    """An archived chore is left as it is."""
    chore_ref_id = await _create_chore(world)
    await _archive(world, chore_ref_id)
    async with world.uow() as uow:
        before = await uow.get_for(Chore).load_by_id(chore_ref_id, allow_archived=True)

    await _archive(world, chore_ref_id)

    async with world.uow() as uow:
        after = await uow.get_for(Chore).load_by_id(chore_ref_id, allow_archived=True)
    assert after.version == before.version


async def test_all_it_owns_is_archived_with_it(world: World) -> None:
    """Its time blocks, links, note and publishing too, so nobody sees it."""
    chore = await a_dressed_up_chore(world)

    await _archive(world, chore.ref_id)

    hanging = await what_hangs_off(world, chore_link(chore))
    assert all(hanging.values()), hanging
    assert all(all(found) for found in hanging.values()), hanging
    time_blocks = (await what_else_hangs_off(world, chore_link(chore)))["time_blocks"]
    assert time_blocks == [True]
