"""Tests for removing a journal."""

import pytest
from jupiter.core.apps.journals.stats import JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    generated_journals,
    journal_link,
    journals_of,
    writing_tasks_of,
)
from jupiter.core.apps.journals.use_case.load import (
    JournalLoadArgs,
    JournalLoadUseCase,
)
from jupiter.core.apps.journals.use_case.remove import (
    JournalRemoveArgs,
    JournalRemoveUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import plan_in_a_week
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink


async def test_a_journal_is_removed_with_all_it_owns(world: World) -> None:
    """Its note, stats, tags, publishing and writing task, out of its time plan."""
    [journal] = await generated_journals(world)
    [writing_task] = await writing_tasks_of(world, journal)
    await plan_in_a_week(world, writing_task)
    await dress_up(
        world,
        journal_link(journal),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )

    await world.execute(JournalRemoveUseCase, JournalRemoveArgs(ref_id=journal.ref_id))

    assert await journals_of(world) == []
    assert all(
        found == []
        for found in (await what_hangs_off(world, journal_link(journal))).values()
    )
    async with world.uow() as uow:
        assert (
            await uow.get(JournalStatsRepository).load_by_key_optional(journal.ref_id)
            is None
        )
        assert (
            await uow.get_for(TimePlanActivity).find_all_generic(
                parent_ref_id=None,
                allow_archived=True,
                target=EntityLink.std("InboxTask", writing_task.ref_id),
            )
            == []
        )


async def test_a_writer_can_remove_a_shared_journal(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.WRITER)
    await invite(world, journal_link(journal), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalRemoveUseCase,
            JournalRemoveArgs(ref_id=journal.ref_id),
            as_user=carol,
        )
    await world.execute(
        JournalRemoveUseCase, JournalRemoveArgs(ref_id=journal.ref_id), as_user=bob
    )

    assert await journals_of(world) == []


async def test_who_a_removed_journal_was_shared_with_cannot_read_the_next_one(
    world: World,
) -> None:
    """Even if it were the newest, its id is not given to another."""
    bob = await another_user(world)
    removed = await a_journal(world)
    await invite(world, journal_link(removed), bob)
    await world.execute(JournalRemoveUseCase, JournalRemoveArgs(ref_id=removed.ref_id))

    after = await a_journal(world, "2026-07-01")

    assert after.ref_id != removed.ref_id
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalLoadUseCase,
            JournalLoadArgs(ref_id=after.ref_id, allow_archived=False),
            as_user=bob,
        )
