"""Tests for loading a time plan question."""

import pytest
from jupiter.core.apps.time_plans.sub.question.use_case.archive import (
    TimePlanQuestionArchiveArgs,
    TimePlanQuestionArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.question.use_case.load import (
    TimePlanQuestionLoadArgs,
    TimePlanQuestionLoadUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import a_question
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
        TimePlanQuestionLoadUseCase,
        TimePlanQuestionLoadArgs(ref_id=question.ref_id, allow_archived=None),
    )
    assert loaded.time_plan_question == question

    await world.execute(
        TimePlanQuestionArchiveUseCase,
        TimePlanQuestionArchiveArgs(ref_id=question.ref_id),
    )
    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TimePlanQuestionLoadUseCase,
            TimePlanQuestionLoadArgs(ref_id=question.ref_id, allow_archived=False),
        )
    archived = await world.execute(
        TimePlanQuestionLoadUseCase,
        TimePlanQuestionLoadArgs(ref_id=question.ref_id, allow_archived=True),
    )
    assert archived.time_plan_question.archived


async def test_another_users_question_is_out_of_reach(world: World) -> None:
    """Questions are not shared."""
    bob = await another_user(world)
    question = await a_question(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimePlanQuestionLoadUseCase,
            TimePlanQuestionLoadArgs(ref_id=question.ref_id, allow_archived=None),
            as_user=bob,
        )
