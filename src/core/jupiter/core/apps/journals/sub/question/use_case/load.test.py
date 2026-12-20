"""Tests for loading a journal question."""

import pytest
from jupiter.core.apps.journals.sub.question.use_case.archive import (
    JournalQuestionArchiveArgs,
    JournalQuestionArchiveUseCase,
)
from jupiter.core.apps.journals.sub.question.use_case.load import (
    JournalQuestionLoadArgs,
    JournalQuestionLoadUseCase,
)
from jupiter.core.apps.journals.testing.builders import a_question
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_question_is_loaded_archived_only_when_asked(world: World) -> None:
    """Live ones always."""
    question = await a_question(world)

    loaded = await world.execute(
        JournalQuestionLoadUseCase,
        JournalQuestionLoadArgs(ref_id=question.ref_id, allow_archived=None),
    )
    assert loaded.journal_question == question

    await world.execute(
        JournalQuestionArchiveUseCase,
        JournalQuestionArchiveArgs(ref_id=question.ref_id),
    )
    with pytest.raises(EntityNotFoundError):
        await world.execute(
            JournalQuestionLoadUseCase,
            JournalQuestionLoadArgs(ref_id=question.ref_id, allow_archived=False),
        )
    archived = await world.execute(
        JournalQuestionLoadUseCase,
        JournalQuestionLoadArgs(ref_id=question.ref_id, allow_archived=True),
    )
    assert archived.journal_question.archived


async def test_another_users_question_is_out_of_reach(world: World) -> None:
    """Questions are not shared."""
    bob = await another_user(world)
    question = await a_question(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalQuestionLoadUseCase,
            JournalQuestionLoadArgs(ref_id=question.ref_id, allow_archived=None),
            as_user=bob,
        )
