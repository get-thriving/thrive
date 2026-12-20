"""Tests for putting the time plan questions of a period in order."""

import pytest
from jupiter.core.apps.time_plans.sub.question.use_case.archive import (
    TimePlanQuestionArchiveArgs,
    TimePlanQuestionArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.question.use_case.reorder import (
    TimePlanQuestionReorderArgs,
    TimePlanQuestionReorderUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_question,
    the_time_plan_domain,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _reorder(world: World, *order: EntityId) -> None:
    await world.execute(
        TimePlanQuestionReorderUseCase,
        TimePlanQuestionReorderArgs(
            period=RecurringTaskPeriod.WEEKLY, order_of_questions=list(order)
        ),
    )


async def test_the_questions_take_the_order_given(world: World) -> None:
    """Of their period, the archived ones left out."""
    first = await a_question(world, "First")
    second = await a_question(world, "Second")
    old = await a_question(world, "Old")
    await world.execute(
        TimePlanQuestionArchiveUseCase, TimePlanQuestionArchiveArgs(ref_id=old.ref_id)
    )

    await _reorder(world, second.ref_id, first.ref_id)

    collection = await the_time_plan_domain(world)
    assert collection.order_of_questions[RecurringTaskPeriod.WEEKLY] == [
        second.ref_id,
        first.ref_id,
    ]


async def test_an_order_that_is_not_of_the_questions_there_is_refused(
    world: World,
) -> None:
    """Missing one, with one too many, or with one twice."""
    first = await a_question(world, "First")
    second = await a_question(world, "Second")
    monthly = await a_question(world, "Monthly", RecurringTaskPeriod.MONTHLY)

    for wrong in (
        [first.ref_id],
        [first.ref_id, second.ref_id, monthly.ref_id],
        [first.ref_id, second.ref_id, first.ref_id],
    ):
        with pytest.raises(InputValidationError, match="does not match"):
            await _reorder(world, *wrong)

    collection = await the_time_plan_domain(world)
    assert collection.order_of_questions[RecurringTaskPeriod.WEEKLY] == [
        first.ref_id,
        second.ref_id,
    ]
