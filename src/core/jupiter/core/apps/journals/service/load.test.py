"""Tests for loading a journal with what hangs off it."""

import pytest
from jupiter.core.apps.journals.root import Journal
from jupiter.core.apps.journals.service.load import (
    JournalLoadResult,
    JournalLoadService,
)
from jupiter.core.apps.journals.stats import JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    generated_journals,
    journal_link,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    journal: Journal,
    *,
    user_ref_id: EntityId | None = None,
    allow_archived: bool = False,
    include_sub_period_journals: bool = True,
    include_publish_entity: bool = True,
) -> JournalLoadResult:
    async with world.uow() as uow:
        return await JournalLoadService().do_it(
            uow,
            journal,
            user_ref_id=user_ref_id,
            allow_archived=allow_archived,
            include_sub_period_journals=include_sub_period_journals,
            include_publish_entity=include_publish_entity,
        )


async def test_a_journal_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its note, stats, tags, publishing, owner and the access of who asks."""
    journal = await a_journal(world)
    await dress_up(
        world,
        journal_link(journal),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )

    result = await _load(world, journal, user_ref_id=world.user_ref_id)

    assert result.journal.ref_id == journal.ref_id
    assert result.note.owner == journal_link(journal)
    assert result.journal_stats.journal.ref_id == journal.ref_id
    assert result.writing_task is None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.publish_entity is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert result.sub_period_journals == []


async def test_what_is_not_asked_for_is_left_out(world: World) -> None:
    """The access of nobody in particular, the publishing, the journals under it."""
    journal = await a_journal(world, period=RecurringTaskPeriod.MONTHLY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    await dress_up(
        world,
        journal_link(journal),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )

    result = await _load(
        world, journal, include_sub_period_journals=False, include_publish_entity=False
    )

    assert result.access_status is None
    assert result.publish_entity is None
    assert result.sub_period_journals == []
    assert result.tags != []


async def test_a_generated_journal_comes_with_its_writing_task(world: World) -> None:
    """The one the generation made for it."""
    [journal] = await generated_journals(world)

    result = await _load(world, journal)

    assert result.writing_task is not None
    assert str(result.writing_task.name) == "Write weekly journal for 2026:W25"


async def test_the_journals_of_shorter_periods_inside_it_come_along(
    world: World,
) -> None:
    """Live ones within its span, not the ones outside it or archived."""
    monthly = await a_journal(world, "2026-06-15", RecurringTaskPeriod.MONTHLY)
    weekly = await a_journal(world, "2026-06-08", RecurringTaskPeriod.WEEKLY)
    daily = await a_journal(world, "2026-06-20", RecurringTaskPeriod.DAILY)
    await a_journal(world, "2026-07-06", RecurringTaskPeriod.WEEKLY)
    archived = await a_journal(world, "2026-06-01", RecurringTaskPeriod.DAILY)
    async with world.uow() as uow:
        await uow.get_for(Journal).save(
            archived.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    result = await _load(world, monthly)

    assert sorted(it.ref_id.as_int() for it in result.sub_period_journals) == sorted(
        [weekly.ref_id.as_int(), daily.ref_id.as_int()]
    )


async def test_one_shared_journal_does_not_show_the_unshared_ones_under_it(
    world: World,
) -> None:
    """Bob sees only the journals under it Ada shared with him too."""
    bob = await another_user(world)
    monthly = await a_journal(world, "2026-06-15", RecurringTaskPeriod.MONTHLY)
    shared_weekly = await a_journal(world, "2026-06-08", RecurringTaskPeriod.WEEKLY)
    await a_journal(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    await invite(world, journal_link(monthly), bob)
    await invite(world, journal_link(shared_weekly), bob)

    for_bob = await _load(world, monthly, user_ref_id=bob)
    for_ada = await _load(world, monthly, user_ref_id=world.user_ref_id)

    assert [it.ref_id for it in for_bob.sub_period_journals] == [shared_weekly.ref_id]
    assert len(for_ada.sub_period_journals) == 2
    assert for_bob.owner.ref_id == world.user_ref_id
    assert for_bob.access_status is not None
    assert for_bob.access_status.access_level == AccessLevel.READER


async def test_an_archived_journal_loads_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    journal = await a_journal(world)
    async with world.uow() as uow:
        await uow.get_for(Journal).save(
            journal.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await _load(world, journal)
    assert (await _load(world, journal, allow_archived=True)).journal.archived


async def test_a_journal_without_its_note_or_stats_is_broken(world: World) -> None:
    """Neither is ever missing for a journal that was made right."""
    journal = await a_journal(world)
    async with world.uow() as uow:
        await uow.get(JournalStatsRepository).remove(journal.ref_id)

    with pytest.raises(Exception, match="Journal stats not found"):
        await _load(world, journal)

    other = await a_journal(world, "2026-06-22")
    async with world.uow() as uow:
        [note] = await uow.get_for(Note).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=journal_link(other)
        )
        await uow.get_for(Note).remove(world.domain_context(), note.ref_id)

    with pytest.raises(EntityNotFoundError, match="Could not find note"):
        await _load(world, other)
