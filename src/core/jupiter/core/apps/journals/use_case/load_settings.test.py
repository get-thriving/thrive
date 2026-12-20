"""Tests for loading the journal settings of a workspace."""

import pytest
from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.apps.journals.testing.builders import (
    change_settings,
    generated_journals,
)
from jupiter.core.apps.journals.use_case.load_settings import (
    JournalLoadSettingsArgs,
    JournalLoadSettingsResult,
    JournalLoadSettingsUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _settings(
    world: World, as_user: EntityId | None = None
) -> JournalLoadSettingsResult:
    return await world.execute(
        JournalLoadSettingsUseCase, JournalLoadSettingsArgs(), as_user=as_user
    )


async def test_a_new_workspace_writes_a_weekly_journal_with_a_task(
    world: World,
) -> None:
    """Three days ahead, with no writing tasks made yet."""
    settings = await _settings(world)

    assert settings.periods == [RecurringTaskPeriod.WEEKLY]
    assert (
        settings.generation_approach == JournalGenerationApproach.BOTH_JOURNAL_AND_TASK
    )
    assert settings.generation_in_advance_days == {RecurringTaskPeriod.WEEKLY: 3}
    assert settings.writing_task_gen_params is not None
    assert settings.writing_task_gen_params.eisen == Eisen.IMPORTANT
    assert settings.writing_task_gen_params.difficulty == Difficulty.MEDIUM
    assert settings.include_aspects_in_note is False
    assert settings.include_goals_in_note is False
    assert settings.writing_tasks == []


async def test_the_settings_are_as_they_were_last_changed(world: World) -> None:
    """With the writing tasks made so far."""
    await generated_journals(world)
    await change_settings(
        world,
        writing_task_eisen=Eisen.REGULAR,
        include_aspects_in_note=True,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_duration_mins=30,
        scheduling_event_count=1,
    )

    settings = await _settings(world)

    assert settings.writing_task_gen_params is not None
    assert settings.writing_task_gen_params.eisen == Eisen.REGULAR
    assert settings.include_aspects_in_note is True
    assert (
        settings.writing_task_scheduling_params.schedulability
        == Schedulability.SCHEDULABLE
    )
    assert settings.writing_task_scheduling_params.event_duration_mins == 30
    assert [str(task.name) for task in settings.writing_tasks] == [
        "Write weekly journal for 2026:W25"
    ]


async def test_each_user_has_settings_of_their_own(world: World) -> None:
    """Changing Ada's leaves Bob's as they were."""
    bob = await another_user(world)
    await change_settings(world, include_goals_in_note=True)

    assert (await _settings(world)).include_goals_in_note is True
    assert (await _settings(world, as_user=bob)).include_goals_in_note is False


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await _settings(world)
