"""Tests for starting a journal by hand."""

import pytest
from jupiter.core.apps.journals.root import JournalExistsForDatePeriodCombinationError
from jupiter.core.apps.journals.source import JournalSource
from jupiter.core.apps.journals.stats import JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import (
    a_journal_written,
    a_question,
    journal_link,
    journals_of,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import grant_of
from jupiter.core.common.sub.notes.content_block import HeadingBlock
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_journal_is_started_with_its_note_and_stats(world: World) -> None:
    """Its owner is the one who starts it, and it has no writing task."""
    await a_question(world, "What went well?")

    result = await a_journal_written(world)

    journal = result.new_journal
    assert journal.name == EntityName("Weekly journal for 2026-06-15")
    assert journal.source == JournalSource.USER
    assert result.new_note.owner == journal_link(journal)
    assert [
        block.text
        for block in result.new_note.content
        if isinstance(block, HeadingBlock)
    ] == ["What went well?"]
    async with world.uow() as uow:
        stats = await uow.get(JournalStatsRepository).load_by_key_optional(
            journal.ref_id
        )
    assert stats is not None
    assert stats.report.period == RecurringTaskPeriod.WEEKLY
    grant = await grant_of(world, journal_link(journal), world.user_ref_id)
    assert grant is not None
    assert grant.access_level == AccessLevel.OWNER


async def test_the_note_has_the_questions_and_sections_asked_for(
    world: World,
) -> None:
    """Whatever the settings say."""
    first = await a_question(world, "First", RecurringTaskPeriod.QUARTERLY)
    await a_question(world, "Second", RecurringTaskPeriod.QUARTERLY)
    await an_aspect(world, "Health")

    result = await a_journal_written(
        world,
        period=RecurringTaskPeriod.QUARTERLY,
        question_ref_ids=[first.ref_id],
        include_aspects=True,
        include_goals=False,
    )

    assert [
        block.text
        for block in result.new_note.content
        if isinstance(block, HeadingBlock)
    ] == ["First", "⭐ Health"]


async def test_there_is_one_journal_per_period_and_day(world: World) -> None:
    """Another period on the same day is fine."""
    await a_journal_written(world)
    await a_journal_written(world, period=RecurringTaskPeriod.MONTHLY)

    with pytest.raises(JournalExistsForDatePeriodCombinationError):
        await a_journal_written(world)
    assert len(await journals_of(world)) == 2


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await a_journal_written(world)
