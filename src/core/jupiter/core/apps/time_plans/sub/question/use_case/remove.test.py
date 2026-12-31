"""Tests for removing a time plan question."""

import pytest
from jupiter.core.apps.time_plans.sub.question.root import TimePlanQuestion
from jupiter.core.apps.time_plans.sub.question.use_case.archive import (
    TimePlanQuestionArchiveArgs,
    TimePlanQuestionArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.question.use_case.remove import (
    TimePlanQuestionRemoveArgs,
    TimePlanQuestionRemoveUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_question,
    the_time_plan_domain,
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
        TimePlanQuestionArchiveUseCase,
        TimePlanQuestionArchiveArgs(ref_id=second.ref_id),
    )

    for question in (first, second):
        await world.execute(
            TimePlanQuestionRemoveUseCase,
            TimePlanQuestionRemoveArgs(ref_id=question.ref_id),
        )

    async with world.uow() as uow:
        for question in (first, second):
            with pytest.raises(EntityNotFoundError):
                await uow.get_for(TimePlanQuestion).load_by_id(
                    question.ref_id, allow_archived=True
                )
    collection = await the_time_plan_domain(world)
    assert collection.order_of_questions[RecurringTaskPeriod.WEEKLY] == []


async def test_only_the_owner_removes_their_questions(world: World) -> None:
    """Bob cannot reach Ada's."""
    bob = await another_user(world)
    question = await a_question(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimePlanQuestionRemoveUseCase,
            TimePlanQuestionRemoveArgs(ref_id=question.ref_id),
            as_user=bob,
        )
