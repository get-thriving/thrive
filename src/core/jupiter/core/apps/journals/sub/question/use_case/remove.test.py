"""Tests for removing a journal question."""

import pytest
from jupiter.core.apps.journals.sub.question.root import JournalQuestion
from jupiter.core.apps.journals.sub.question.use_case.archive import (
    JournalQuestionArchiveArgs,
    JournalQuestionArchiveUseCase,
)
from jupiter.core.apps.journals.sub.question.use_case.remove import (
    JournalQuestionRemoveArgs,
    JournalQuestionRemoveUseCase,
)
from jupiter.core.apps.journals.testing.builders import (
    a_question,
    the_journal_collection,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_question_is_removed_and_leaves_the_order(world: World) -> None:
    """An archived one too."""
    first = await a_question(world, "First")
    second = await a_question(world, "Second")
    await world.execute(
        JournalQuestionArchiveUseCase, JournalQuestionArchiveArgs(ref_id=second.ref_id)
    )

    for question in (first, second):
        await world.execute(
            JournalQuestionRemoveUseCase,
            JournalQuestionRemoveArgs(ref_id=question.ref_id),
        )

    async with world.uow() as uow:
        for question in (first, second):
            with pytest.raises(EntityNotFoundError):
                await uow.get_for(JournalQuestion).load_by_id(
                    question.ref_id, allow_archived=True
                )
    collection = await the_journal_collection(world)
    assert collection.order_of_questions[RecurringTaskPeriod.WEEKLY] == []


async def test_only_the_owner_removes_their_questions(world: World) -> None:
    """Bob cannot reach Ada's."""
    bob = await another_user(world)
    question = await a_question(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalQuestionRemoveUseCase,
            JournalQuestionRemoveArgs(ref_id=question.ref_id),
            as_user=bob,
        )
