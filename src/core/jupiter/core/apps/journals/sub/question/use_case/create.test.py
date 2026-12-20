"""Tests for making a journal question."""

import pytest
from jupiter.core.apps.journals.sub.question.use_case.create import (
    JournalQuestionCreateArgs,
    JournalQuestionCreateUseCase,
)
from jupiter.core.apps.journals.testing.builders import (
    a_question,
    the_journal_collection,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_question_goes_last_in_the_order_of_its_period(
    world: World,
) -> None:
    """The other periods keep theirs."""
    first = await a_question(world, "First")
    monthly = await a_question(world, "Monthly", RecurringTaskPeriod.MONTHLY)
    second = await a_question(world, "Second")

    collection = await the_journal_collection(world)

    assert str(second.name) == "Second"
    assert second.period == RecurringTaskPeriod.WEEKLY
    assert second.journal_collection.ref_id == collection.ref_id
    assert collection.order_of_questions[RecurringTaskPeriod.WEEKLY] == [
        first.ref_id,
        second.ref_id,
    ]
    assert collection.order_of_questions[RecurringTaskPeriod.MONTHLY] == [
        monthly.ref_id
    ]


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            JournalQuestionCreateUseCase,
            JournalQuestionCreateArgs(
                name=EntityName("What went well?"), period=RecurringTaskPeriod.WEEKLY
            ),
        )
