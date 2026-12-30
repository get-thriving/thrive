"""Tests for changing the journal settings of a workspace."""

import pytest
from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    change_settings,
    generated_journals,
    journals_of,
    the_journal_collection,
    writing_tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _turn_off(world: World) -> None:
    await change_settings(
        world,
        generation_approach=JournalGenerationApproach.NONE,
        generation_in_advance_days={},
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )


async def test_turning_generation_off_archives_what_it_made(world: World) -> None:
    """The generated journals and their writing tasks, not the ones written by hand."""
    [generated] = await generated_journals(world)
    written = await a_journal(world, "2026-06-22")

    await _turn_off(world)

    journals = {it.ref_id: it for it in await journals_of(world)}
    assert journals[generated.ref_id].archived
    assert not journals[written.ref_id].archived
    assert [it.archived for it in await writing_tasks_of(world, generated)] == [True]
    collection = await the_journal_collection(world)
    assert collection.generation_approach == JournalGenerationApproach.NONE
    assert collection.writing_task_gen_params is None


async def test_keeping_only_journals_archives_the_writing_tasks(world: World) -> None:
    """The journals stay."""
    [generated] = await generated_journals(world)

    await change_settings(
        world,
        generation_approach=JournalGenerationApproach.ONLY_JOURNAL,
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )

    [journal] = await journals_of(world)
    assert not journal.archived
    assert [it.archived for it in await writing_tasks_of(world, generated)] == [True]


async def test_a_period_dropped_has_its_journals_archived_and_a_new_one_made(
    world: World,
) -> None:
    """Weekly ones give way to monthly ones."""
    [weekly] = await generated_journals(world)

    await change_settings(
        world,
        periods=[RecurringTaskPeriod.MONTHLY],
        generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 3},
    )

    journals = {it.period: it for it in await journals_of(world)}
    assert journals[RecurringTaskPeriod.WEEKLY].ref_id == weekly.ref_id
    assert journals[RecurringTaskPeriod.WEEKLY].archived
    assert not journals[RecurringTaskPeriod.MONTHLY].archived
    assert [
        it.archived
        for it in await writing_tasks_of(world, journals[RecurringTaskPeriod.MONTHLY])
    ] == [False]


async def test_settings_that_do_not_add_up_are_refused(world: World) -> None:
    """A period without its days in advance."""
    with pytest.raises(InputValidationError, match="days in advance"):
        await change_settings(world, periods=[RecurringTaskPeriod.MONTHLY])


async def test_one_user_changing_settings_leaves_another_alone(world: World) -> None:
    """Bob turning his off archives nothing of Ada's."""
    bob = await another_user(world)
    [adas] = await generated_journals(world)

    await change_settings(
        world,
        as_user=bob,
        generation_approach=JournalGenerationApproach.NONE,
        generation_in_advance_days={},
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )

    [journal] = await journals_of(world)
    assert journal.ref_id == adas.ref_id
    assert not journal.archived


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await _turn_off(world)


async def test_what_is_archived_goes_by_the_day_of_the_user(world: World) -> None:
    """June's journal is still this month's in New York, though not in UTC."""
    await change_settings(
        world,
        periods=[RecurringTaskPeriod.MONTHLY],
        generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 3},
    )
    await spend_the_evening_in_new_york(world)

    await _turn_off(world)

    assert [journal.archived for journal in await journals_of(world)] == [True]
