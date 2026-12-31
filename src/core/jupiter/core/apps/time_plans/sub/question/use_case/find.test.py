"""Tests for finding time plan questions."""

from jupiter.core.apps.time_plans.sub.question.use_case.archive import (
    TimePlanQuestionArchiveArgs,
    TimePlanQuestionArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.question.use_case.find import (
    TimePlanQuestionFindArgs,
    TimePlanQuestionFindResult,
    TimePlanQuestionFindUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import a_question
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    filter_periods: list[RecurringTaskPeriod] | None = None,
    as_user: EntityId | None = None,
) -> TimePlanQuestionFindResult:
    return await world.execute(
        TimePlanQuestionFindUseCase,
        TimePlanQuestionFindArgs(
            allow_archived=allow_archived,
            filter_ref_ids=filter_ref_ids,
            filter_periods=filter_periods,
        ),
        as_user=as_user,
    )


def _names(result: TimePlanQuestionFindResult) -> set[str]:
    return {str(question.name) for question in result.questions}


async def test_the_questions_are_found_with_their_order(world: World) -> None:
    """By period, by id, archived ones when asked."""
    first = await a_question(world, "First")
    old = await a_question(world, "Old")
    monthly = await a_question(world, "Monthly", RecurringTaskPeriod.MONTHLY)
    await world.execute(
        TimePlanQuestionArchiveUseCase, TimePlanQuestionArchiveArgs(ref_id=old.ref_id)
    )

    everything = await _find(world)

    assert _names(everything) == {"First", "Monthly"}
    assert everything.order_of_questions == {
        RecurringTaskPeriod.WEEKLY: [first.ref_id],
        RecurringTaskPeriod.MONTHLY: [monthly.ref_id],
    }
    assert _names(await _find(world, allow_archived=True)) == {
        "First",
        "Old",
        "Monthly",
    }
    assert _names(await _find(world, filter_periods=[RecurringTaskPeriod.MONTHLY])) == {
        "Monthly"
    }
    assert _names(await _find(world, filter_ref_ids=[first.ref_id])) == {"First"}


async def test_each_user_finds_only_their_own(world: World) -> None:
    """Bob has none of Ada's."""
    bob = await another_user(world)
    await a_question(world)

    result = await _find(world, as_user=bob)

    assert result.questions == []
